"""Execute the built PE harness under an isolated task-local Wine prefix."""
import hashlib
import argparse
import json
import os
import re
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--distance', action='store_true')
    parser.add_argument('--targeting', action='store_true')
    options = parser.parse_args()
    runtime = HERE / 'runtime'
    wine = runtime / 'wine-10.0-amd64-wow64/bin/wine'
    prefix = runtime / 'prefix'
    temporary = runtime / 'tmp'
    temporary.mkdir(exist_ok=True)
    logs = HERE / 'runtime-results'
    logs.mkdir(exist_ok=True)
    run_id = time.strftime('%Y%m%d-%H%M%S')
    label = 'distance-smoke' if options.distance else 'smoke'
    log = logs / (run_id + '-' + label + '.log')
    report_path = logs / (run_id + '-' + label + '.json')
    env = dict(os.environ, WINEPREFIX=str(prefix), WINEARCH='win64',
               WINEDEBUG='-all,err+all', WINEDLLOVERRIDES='mscoree,mshtml=', TMPDIR=str(temporary),
               XDG_CACHE_HOME=str(runtime / 'cache'))
    names = ['duohe.dll', 'unified_distance_smoke.exe'] if options.distance else ['duohe.dll', 'unified_worker_smoke.exe']
    if options.distance:
        from build_distance import SHA
        if hashlib.sha256((HERE.parents[1] / 'gamemd.exe').read_bytes()).hexdigest() != SHA:
            raise ValueError('Wrong original executable for the distance comparison')
    working_directory = HERE / 'build'
    if options.targeting:
        import shutil
        working_directory = Path('/tmp') / ('duohe-targeting-smoke-' + run_id)
        working_directory.mkdir()
        for name in names:
            shutil.copy2(HERE / 'build' / name, working_directory / name)
        config = (HERE / 'build' / 'duohe.ini').read_text().replace(
            'EnableAutoTarget=0', 'EnableAutoTarget=1')
        (working_directory / 'duohe.ini').write_text(config)
    command = [str(wine), str(working_directory / names[1])]
    artifacts = {name: hashlib.sha256((HERE / 'build' / name).read_bytes()).hexdigest()
                 for name in names}
    report = {'status': 'running', 'command': command, 'prefix': str(prefix),
              'artifact_sha256': artifacts, 'log': str(log),
              'limitations': ['Wine compatibility runtime, not a Windows installation.',
                             'Standalone worker lifecycle test, not game or speedup validation.']}
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    started = time.monotonic()
    with log.open('wb') as output:
        process = subprocess.Popen(command, cwd=working_directory, env=env,
                                   stdout=output, stderr=subprocess.STDOUT)
        report['pid'] = process.pid
        report_path.write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps({'pid': process.pid, 'report': str(report_path), 'log': str(log)}), flush=True)
        code = process.wait()
    text = log.read_text(errors='replace')
    if options.distance:
        report['timings_us'] = [
            {'vectors': int(n), 'original': float(original), 'parallel_with_copy': float(parallel)}
            for n, original, parallel in re.findall(
                r'^timing n=(\d+) original_us=([\d.]+) parallel_copy_us=([\d.]+)', text, re.M)]
    expected = [f'cycle {i}:' for i in range(5)]
    report.update(exit_code=code, elapsed_seconds=time.monotonic() - started,
                  completed_cycles=sum(s in text for s in expected),
                  status='passed' if code == 0 and all(s in text for s in expected) else 'failed')
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    print(text, flush=True)
    print(json.dumps(report, indent=2), flush=True)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
