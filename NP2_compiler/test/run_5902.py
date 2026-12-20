"""Run the local 2barrel regression on a non-input desktop only."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import time

import psutil
from launcher_lib.tools import np2_desktop
from launcher_lib.tools.collect_np2_runtime import ReadOnlyProcess

TEST = Path(__file__).resolve().parent
GAME = TEST / 'ie5902'


def run(source, goal):
    np2_desktop.GAME = GAME
    desktop = np2_desktop.TestDesktop()
    loader = child = reader = None
    samples = []
    result = dict(image=source.name, sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                  desktop=desktop.name, frames=samples, passed=False)
    try:
        shutil.copyfile(source, GAME / 'gamemd.exe')
        for path in [*GAME.glob('except*.txt'), GAME/'DEBUG.txt', GAME/'syringe.log']:
            if path.exists():
                path.rename(GAME / f'{time.time_ns()}-{path.name}')
        start = time.monotonic()
        loader = desktop.launch(GAME/'Syringe.exe', '"gamemd.exe" -SPAWN -LOG')
        while time.monotonic()-start < 110:
            time.sleep(.5)
            error = next(GAME.glob('except*.txt'), None)
            if error:
                time.sleep(.5)
                result['error'] = error.read_text(errors='replace')[:750]
                break
            if not loader.is_running():
                result['error'] = 'loader exited'
                break
            if child is None:
                child = next((p for p in loader.children() if Path(p.exe()) == GAME/'gamemd.exe'), None)
                if child is None:
                    continue
                desktop.check(child)
                reader = ReadOnlyProcess(child.pid)
            reader.ensure_alive()
            frame = int.from_bytes(reader.read(0xa8ed84,4),'little')
            if not samples or frame != samples[-1]:
                samples.append(frame)
                print(source.name,round(time.monotonic()-start,1),frame,flush=True)
            if len(samples)>=4 and goal <= frame < 1000000 and samples[-3]<samples[-2]<frame:
                result['passed'] = True
                break
    finally:
        if reader:
            reader.close()
        for proc in (child,loader):
            if proc and proc.is_running():
                proc.terminate()
                proc.wait(5)
        desktop.close()
        for name in ('DEBUG.txt','syringe.log'):
            if (GAME/name).exists():
                result[name] = (GAME/name).read_bytes()[-450:].decode(errors='replace')
        print(result,flush=True)
        with (GAME/'runs.jsonl').open('a',encoding='utf8') as out:
            print(json.dumps(result),file=out)
    return result['passed']


if __name__ == '__main__':
    sys.exit(0 if run(Path(sys.argv[1]),int(sys.argv[2])) else 1)
