"""Double-click, read-only NP2 game monitor for Windows."""

import ctypes
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

from multiplayer_diagnose import watch


class WatchArgs:
    exe = "gamemd.exe"
    seconds = None
    interval = 0.2


def ensure_admin():
    if ctypes.windll.shell32.IsUserAnAdmin():
        return True
    print("游戏以管理员身份运行，诊断程序正在申请相同权限...")
    executable = sys.executable
    arguments = sys.argv[1:] if getattr(sys, "frozen", False) else sys.argv
    result = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", executable, subprocess.list2cmdline(arguments), os.getcwd(), 1)
    if result <= 32:
        raise OSError(f"管理员授权未完成，ShellExecuteW 返回 {result}")
    return False


def main():
    if sys.platform != "win32":
        print("此诊断程序需要在 Windows 上运行。")
        return 1
    if not ensure_admin():
        return 0

    output = Path(f"multiplayer-game-{datetime.datetime.now():%Y%m%d-%H%M%S}.jsonl")

    def emit(event, **fields):
        line = json.dumps({"time": datetime.datetime.now().astimezone().isoformat(),
                           "event": event, **fields}, ensure_ascii=False)
        with output.open("a", encoding="utf-8") as stream:
            stream.write(line + "\n")
        if event != "sample":
            print(line, flush=True)

    print("正在持续等待 gamemd.exe。每次启动游戏都会记录，退出后继续等待下一局。")
    print("监控只读取游戏状态，不占用 UDP 1234；按 Ctrl+C 停止。")
    emit("monitor_started", elevated=True, mode="continuous")
    failed = False
    session_id = 0
    try:
        while True:
            session_id += 1
            state = {"detected": False, "attached": False, "samples": 0,
                     "first_frame": None, "last_frame": None, "exit_code": None,
                     "read_errors": 0, "mismatch_samples": 0}

            def session_emit(event, **fields):
                if event == "game_detected":
                    state["detected"] = True
                elif event == "attached":
                    state["attached"] = True
                elif event == "sample":
                    state["samples"] += 1
                    frame = fields.get("frame")
                    if state["first_frame"] is None:
                        state["first_frame"] = frame
                    state["last_frame"] = frame
                    if fields.get("observed_mismatches"):
                        state["mismatch_samples"] += 1
                elif event == "read_error":
                    state["read_errors"] += 1
                elif event == "process_exit":
                    state["exit_code"] = fields.get("exit_code")
                emit(event, session_id=session_id, **fields)

            session_emit("session_waiting")
            watch(WatchArgs(), session_emit)
            session_emit("session_finished", **state)
    except KeyboardInterrupt:
        emit("monitor_stopped", reason="keyboard_interrupt")
        print("监控已停止。")
    except (OSError, RuntimeError, ValueError) as exc:
        emit("error", error=str(exc))
        print("监控失败：", exc)
        failed = True
    finally:
        print(f"日志位置：{output.resolve()}")
        input("按回车关闭窗口。")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, EOFError) as exc:
        print(f"无法启动监控：{exc}")
        input("按回车关闭窗口。")
        raise SystemExit(1)
