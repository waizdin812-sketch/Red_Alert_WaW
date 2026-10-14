"""Generic Windows gamemd/network evidence collector.

This monitor works for both the original lobby and Syringe/Spawner. It never
binds UDP 1234; when available it uses pktmon to capture packet metadata.
"""

import datetime
import ctypes
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def ensure_admin():
    if ctypes.windll.shell32.IsUserAnAdmin():
        return True
    args = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    result = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, subprocess.list2cmdline(args), os.getcwd(), 1)
    if result <= 32:
        raise OSError(f"管理员授权未完成，ShellExecuteW 返回 {result}")
    return False


def emit(stream, event, **fields):
    line = {"time": datetime.datetime.now().astimezone().isoformat(),
            "event": event, **fields}
    stream.write(json.dumps(line, ensure_ascii=False) + "\n")
    stream.flush()
    print(json.dumps(line, ensure_ascii=False), flush=True)


def pid_list(exe):
    result = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {exe}", "/FO", "CSV", "/NH"],
                            capture_output=True, text=True, errors="replace", check=False)
    pids = []
    for line in result.stdout.splitlines():
        parts = [x.strip('"') for x in line.split('","')]
        if len(parts) >= 2 and parts[0].lower() == exe.lower():
            try:
                pids.append(int(parts[1]))
            except ValueError:
                pass
    return pids


def endpoints(pid):
    result = subprocess.run(["netstat", "-ano", "-p", "udp"],
                            capture_output=True, text=True, errors="replace", check=False)
    rows = []
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[-1] == str(pid):
            rows.append({"protocol": fields[0], "local": fields[1],
                         "foreign": fields[2], "state": fields[3] if len(fields) > 4 else ""})
    return rows


def main():
    if sys.platform != "win32":
        print("此监控器需要在 Windows 上运行。")
        return 1
    if not ensure_admin():
        return 0
    output = Path(f"multiplayer-network-{datetime.datetime.now():%Y%m%d-%H%M%S}.jsonl")
    pcap = output.with_suffix(".pcapng")
    with output.open("x", encoding="utf-8") as stream:
        emit(stream, "monitor_started", exe="gamemd.exe", capture="pktmon_udp_1234")
        capture = False
        try:
            subprocess.run(["pktmon", "filter", "remove"], capture_output=True, check=False)
            subprocess.run(["pktmon", "filter", "add", "-p", "1234"], capture_output=True, check=False)
            started = subprocess.run(["pktmon", "start", "--etw", "-m", "real-time"],
                                     capture_output=True, text=True, check=False)
            capture = started.returncode == 0
            emit(stream, "packet_capture_started", tool="pktmon", enabled=capture,
                 error=started.stderr.strip() if started.returncode else None)
        except OSError as exc:
            emit(stream, "packet_capture_unavailable", error=str(exc))

        seen = set()
        active = set()
        try:
            while True:
                pids = pid_list("gamemd.exe")
                current = set(pids)
                for pid in pids:
                    if pid not in seen:
                        seen.add(pid)
                        emit(stream, "game_detected", pid=pid, udp=endpoints(pid))
                    else:
                        emit(stream, "endpoint_sample", pid=pid, udp=endpoints(pid))
                for pid in sorted(active - current):
                    emit(stream, "game_exit", pid=pid)
                active = current
                if not pids:
                    time.sleep(0.5)
                else:
                    time.sleep(1.0)
        except KeyboardInterrupt:
            emit(stream, "monitor_stopped", reason="keyboard_interrupt")
        finally:
            if capture:
                subprocess.run(["pktmon", "stop"], capture_output=True, check=False)
                converted = subprocess.run(["pktmon", "etl2pcap", "pktmon.etl", "-o", str(pcap)],
                                           capture_output=True, text=True, check=False)
                emit(stream, "packet_capture_finished", pcap=str(pcap),
                     converted=converted.returncode == 0,
                     error=converted.stderr.strip() if converted.returncode else None)
            emit(stream, "monitor_finished", log=str(output.resolve()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
