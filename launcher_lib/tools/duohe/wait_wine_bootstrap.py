"""Wait for one known bootstrap process, then run exactly one smoke attempt."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def identity(pid):
    try:
        stat = Path(f'/proc/{pid}/stat').read_text()
        fields = stat[stat.rindex(')') + 2:].split()
        return fields[19], fields[0]
    except FileNotFoundError:
        return None


def main(pid):
    first = identity(pid)
    if first is None or first[1] == 'Z':
        raise RuntimeError('Specified bootstrap is not live; inspect current state before retry')
    command = Path(f'/proc/{pid}/cmdline').read_bytes().replace(b'\0', b' ').decode(errors='replace')
    if 'wineboot.exe' not in command or '--init' not in command:
        raise RuntimeError('Refuse to wait on an unrelated process')
    report = HERE / 'runtime-results/bootstrap_wait.json'
    state = {'status': 'waiting', 'pid': pid, 'start_ticks': first[0], 'command': command,
             'started_at': time.time()}
    report.write_text(json.dumps(state, indent=2) + '\n')
    print(json.dumps(state), flush=True)
    while True:
        current = identity(pid)
        if current is None or current[0] != first[0] or current[1] == 'Z':
            break
        time.sleep(5)
    state.update(status='running-smoke', bootstrap_ended_at=time.time())
    report.write_text(json.dumps(state, indent=2) + '\n')
    print('Verified original bootstrap ended; starting one smoke attempt.', flush=True)
    result = subprocess.run([sys.executable, str(HERE / 'run_wine_smoke.py')])
    state.update(status='finished', exit_code=result.returncode, finished_at=time.time())
    report.write_text(json.dumps(state, indent=2) + '\n')
    return result.returncode


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--pid', type=int, required=True)
    raise SystemExit(main(parser.parse_args().pid))
