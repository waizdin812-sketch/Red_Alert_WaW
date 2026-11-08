#!/usr/bin/env python3
"""Attach the RE recorder to the first gamemd.exe in one game directory.

This developer fallback waits for a NEW process in the requested directory.
Polling may miss initialization. Timeout bounds discovery only; recording
freezes on mismatch or manual interruption, and retains hooks until game exit.
The production startup path still needs the native initialization gate.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import psutil

try:
    from .record_re_flight import record_until_exit as record
except ImportError:  # direct script invocation
    from record_re_flight import record_until_exit as record


def find_gamemd(root: Path, *, created_after=None):
    root = root.resolve()
    matches=[]
    for process in psutil.process_iter(["pid", "name", "exe"]):
        try:
            if str(process.info.get("name", "")).lower() != "gamemd.exe":
                continue
            exe = process.info.get("exe")
            if exe and Path(exe).resolve().parent == root:
                if created_after is None or process.create_time() >= created_after:
                    matches.append(process)
        except (psutil.NoSuchProcess, psutil.AccessDenied, OSError, RuntimeError):
            continue
    if len(matches)>1:
        raise RuntimeError('Multiple matching game processes; select an explicit PID')
    return matches[0] if matches else None


def run(root: Path, match_id: str, client_id: str, participants: int,
        output: Path, timeout: float = 120.0, poll: float = 0.1,
        *, pid=None, created_time=None, damage=False) -> dict:
    if not math.isfinite(timeout) or timeout<=0 or not math.isfinite(poll) or poll<=0:
        raise ValueError('timeout and poll must be finite positive seconds')
    if not match_id.strip() or not client_id.strip() or type(participants) is not int or participants<2:
        raise ValueError('A match, client and at least two participants are required')
    if output.exists():
        raise FileExistsError(output)
    if (pid is None)!=(created_time is None):
        raise ValueError('Explicit PID requires its creation time')
    if pid is not None:
        process=psutil.Process(pid)
        if Path(process.exe()).resolve()!=root.resolve()/'gamemd.exe':
            raise ValueError('Explicit process is outside the selected game directory')
        return record(pid,match_id,client_id,participants,output,expected_create_time=created_time,
                      **({'damage':True} if damage else {}))
    created_after=time.time()
    if find_gamemd(root) is not None:
        raise RuntimeError('Game already running; use explicit PID and creation time or start worker before launch')
    deadline = time.monotonic() + timeout
    process = None
    while process is None and time.monotonic() < deadline:
        process = find_gamemd(root,created_after=created_after)
        if process is None:
            time.sleep(poll)
    if process is None:
        raise TimeoutError(f"未在限定时间内找到 {root / 'gamemd.exe'}")
    return record(process.pid, match_id, client_id, participants, output,
                  expected_create_time=process.create_time(),**({'damage':True} if damage else {}))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--match", required=True)
    parser.add_argument("--client", required=True)
    parser.add_argument("--participants", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--pid",type=int,help='Explicit launcher-selected PID; requires --created-time')
    parser.add_argument("--created-time",type=float,help='psutil creation time of the selected process')
    parser.add_argument('--damage',action='store_true',help='experimental nested damage capture; not an initialization guarantee')
    args = parser.parse_args()
    result = run(args.root, args.match, args.client, args.participants,
                 args.output, args.timeout,pid=args.pid,created_time=args.created_time,damage=args.damage)
    print(json.dumps(result,ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
