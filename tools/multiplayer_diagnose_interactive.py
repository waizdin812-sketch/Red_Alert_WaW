"""Double-click UDP 1234 diagnostic. Keep the game closed during this test."""

import ipaddress
import subprocess
import sys
import time
from pathlib import Path

from multiplayer_diagnose import udp_probe

VIRTUAL_PREFIXES = ("10.128.22.", "10.231.81.", "10.140.162.",
                    "10.183.221.", "10.209.148.")


def candidate_ips():
    values = []
    try:
        output = subprocess.check_output(
            ["ipconfig"], text=True, encoding="mbcs", errors="replace")
        adapter = ""
        for line in output.splitlines():
            if line and not line[0].isspace() and line.rstrip().endswith(":"):
                adapter = line.strip()
            for token in line.split():
                try:
                    addr = ipaddress.ip_address(token)
                except ValueError:
                    continue
                if addr.version == 4 and not addr.is_loopback and not addr.is_link_local:
                    values.append((str(addr), adapter))
    except (OSError, subprocess.SubprocessError):
        pass
    values = [item for item in values if item[0].startswith(VIRTUAL_PREFIXES)]
    return sorted(set(values), key=lambda item: (
        not any(word in item[1].lower() for word in ("n2n", "tap", "edge")),
        not item[0].startswith("10."), item[0]))


class Args:
    udp_port = 1234
    interval = 1.0
    seconds = 30.0
    exe = "gamemd.exe"


def emit_file(path, event, **fields):
    import json
    line = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "event": event, **fields}
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(line, ensure_ascii=False) + "\n")
    print(json.dumps(line, ensure_ascii=False), flush=True)


def main():
    if sys.platform != "win32":
        print("此诊断程序需要在 Windows 上运行。")
        return 1
    ips = candidate_ips()
    print("候选虚拟 IPv4 地址：")
    for index, (value, adapter) in enumerate(ips, 1):
        print(f"  {index}. {value}  ({adapter})")
    if len(ips) == 1:
        local = ips[0][0]
        print(f"自动识别本机虚拟 IP：{local}")
    else:
        local = input("请输入本机虚拟 IP 或上方序号（直接回车使用第一个）：").strip()
    if not local:
        if not ips:
            print("没有找到启动器使用的虚拟 IP，请先连接 n2n。")
            return 1
        local = ips[0][0]
    elif local.isdigit() and 1 <= int(local) <= len(ips):
        local = ips[int(local) - 1][0]
    try:
        ipaddress.IPv4Address(local)
        peer = str(ipaddress.IPv4Address(input("请输入对方虚拟 IP：").strip()))
    except ValueError:
        print("IP 地址格式不正确。")
        return 1

    args = Args()
    args.local_ip = local
    args.udp_peer = [peer]
    output = Path(f"multiplayer-diagnostic-{time.strftime('%Y%m%d-%H%M%S')}.jsonl")
    print("请确认双方游戏均已关闭，然后开始 UDP 1234 双向探测。")
    input("双方都准备好后按回车：")
    emit_file(output, "local_config", local_ip=local, peer_ip=peer, udp_port=1234)
    result = {"ping": 0, "pong": 0}

    def emit(event, **fields):
        if event == "udp_ping_received":
            result["ping"] += 1
        elif event == "udp_pong_received":
            result["pong"] += 1
        emit_file(output, event, **fields)

    udp_probe(args, emit)
    passed = bool(result["ping"] and result["pong"])
    emit_file(output, "udp_result", passed=passed, **result)
    print("UDP 1234 双向探测成功。" if passed else "UDP 探测未完成双向往返。")
    print(f"日志已保存：{output.resolve()}")
    input("按回车退出。")
    return 0 if passed else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, EOFError, KeyboardInterrupt) as exc:
        print(f"诊断失败：{exc}")
        input("按回车退出。")
        raise SystemExit(1)
