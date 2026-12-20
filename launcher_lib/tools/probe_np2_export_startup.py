"""Start selected NP2Compiler exports on an isolated desktop and report liveness.

The helper never uses the user's desktop.  It intentionally only checks the
loader-to-game handoff; scenario assertions belong to the individual fixtures.
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from NP2_compiler.compiler import export_game
from np2_desktop import GAME, TestDesktop


BASE = ROOT / 'NP2_compiler' / 'base' / 'gamemd.exe'
WORK = ROOT / '.temp' / 'np2-startup-probe'


def stop(process):
    if process is None:
        return
    try:
        if process.is_running():
            process.kill()
            process.wait(5)
    except (psutil.NoSuchProcess, psutil.AccessDenied):
        pass


def probe(selected):
    WORK.mkdir(parents=True, exist_ok=True)
    candidate = WORK / 'gamemd.exe'
    candidate.unlink(missing_ok=True)
    export_game(BASE, candidate, '5901', selected)
    shutil.copyfile(candidate, GAME / 'gamemd.exe')
    desktop = TestDesktop()
    loader = game = None
    try:
        loader = desktop.launch(GAME / 'Syringe.exe', '"gamemd.exe" -SPAWN -LOG')
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            for process in psutil.process_iter(['name', 'exe']):
                if (process.info['name'] or '').lower() != 'gamemd.exe':
                    continue
                if process.info['exe'] and Path(process.info['exe']).parent == GAME:
                    game = process
                    desktop.check(game)
                    return {'selected': selected, 'started': True}
            if not loader.is_running():
                break
            time.sleep(.1)
        return {'selected': selected, 'started': False,
                'loader_running': loader.is_running()}
    finally:
        stop(game)
        stop(loader)
        desktop.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('patch', nargs='*')
    options = parser.parse_args()
    result = probe(options.patch)
    print(result, flush=True)
    return 0 if result['started'] else 1


if __name__ == '__main__':
    sys.exit(main())
