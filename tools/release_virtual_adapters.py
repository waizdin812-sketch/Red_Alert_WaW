"""Release WAW virtual network adapters by restoring DHCP configuration.

Run this script as Administrator on Windows when a TAP/TUN adapter remains
occupied after multiplayer exits.
"""
import ctypes
import re
import subprocess


def _run(command):
    return subprocess.run(command, capture_output=True, text=True,
                          encoding='mbcs', errors='replace', shell=False)


def find_virtual_adapters():
    # 连接名称可能是“以太网 3”，因此不能只检查名称前缀；
    # 使用 PowerShell 同时读取 Name 与 InterfaceDescription。
    command = (
        "Get-NetAdapter -IncludeHidden | "
        "Where-Object { $_.InterfaceDescription -match 'TAP|TUN|NGNClient' } | "
        "ForEach-Object { $_.Name }"
    )
    result = _run(['powershell', '-NoProfile', '-NonInteractive', '-Command', command])
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def main():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        print('请右键以管理员身份运行此脚本。')
        return 1
    adapters = find_virtual_adapters()
    if not adapters:
        print('未找到 TAP/TUN 虚拟网卡。')
        return 0
    for adapter in adapters:
        result = _run(['netsh', 'interface', 'ipv4', 'set', 'address',
                       adapter, 'dhcp'])
        if result.returncode == 0:
            print(f'已释放网卡: {adapter}')
        else:
            print(f'释放失败: {adapter}\n{result.stderr.strip()}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
