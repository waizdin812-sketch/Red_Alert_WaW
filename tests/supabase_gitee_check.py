# -*- coding: utf-8 -*-
"""独立网络诊断；不修改系统设置，不需要第三方包。"""
import concurrent.futures
import datetime
import os
from pathlib import Path
import re
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

HOSTS = {'Gitee': 'gitee.com', 'Supabase': 'gbstntcxtzmbpehpypio.supabase.co'}
TIMEOUT = 6
LINES = []


def safe(value):
    # 代理 URL 可能带密码，不写入报告。
    return re.sub(r'(?i)(https?://)?[^\s/@;]+:[^\s/@;]+@', '<凭据已隐藏>@', str(value))


def say(value=''):
    value = safe(value)
    LINES.append(value)
    print(value, flush=True)


def https(host, direct=False):
    started = time.monotonic()
    try:
        handler = urllib.request.ProxyHandler({}) if direct else urllib.request.ProxyHandler()
        opener = urllib.request.build_opener(handler)
        # 根路径无需密钥，不读取用户数据；404 也算网络连通。
        with opener.open('https://' + host + '/', timeout=TIMEOUT) as response:
            status = response.status
        return True, f'HTTP {status}，{time.monotonic() - started:.2f}s'
    except urllib.error.HTTPError as exc:
        exc.close()
        return exc.code != 407, f'HTTP {exc.code}（407 表示代理认证失败；其他状态表示已收到 HTTP 响应）'
    except Exception as exc:
        return False, safe(f'{type(exc).__name__}: {exc}')


def probe_address(host, address):
    family, kind, proto, _, dest = address
    stage = 'TCP'
    try:
        with socket.socket(family, kind, proto) as raw:
            raw.settimeout(TIMEOUT)
            raw.connect(dest)
            stage = 'TLS'
            with ssl.create_default_context().wrap_socket(raw, server_hostname=host) as secure:
                tls = secure.version()
                stage = 'HTTP'
                secure.sendall(f'HEAD / HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n'.encode('ascii'))
                first = secure.recv(1024).split(b'\r\n', 1)[0].decode('ascii', 'replace')
                if not first.startswith('HTTP/'):
                    raise OSError('TLS 成功，但未收到有效 HTTP 状态行')
                return dest[0], 'OK', f'{tls}，{first}'
    except Exception as exc:
        return dest[0], stage, safe(f'{type(exc).__name__}: {exc}')


def proxy_info():
    say('\n【代理配置】')
    for key in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY'):
        value = os.environ.get(key) or os.environ.get(key.lower())
        say(f'{key}: {value or "未设置"}')
    say(f'Python urllib 实际发现的代理: {urllib.request.getproxies()}')
    if os.name != 'nt':
        return
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Internet Settings') as key:
            for name in ('ProxyEnable', 'ProxyServer', 'AutoConfigURL', 'AutoDetect'):
                try:
                    value = winreg.QueryValueEx(key, name)[0]
                except FileNotFoundError:
                    value = '未设置（不等于确定禁用）'
                say(f'Windows {name}: {value}')
    except OSError as exc:
        say(f'系统代理读取失败: {exc}')
    try:
        result = subprocess.run(['netsh', 'winhttp', 'show', 'proxy'], capture_output=True,
                                text=True, encoding='oem', errors='replace', timeout=5,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        say('WinHTTP（与 urllib 使用的代理不是同一套设置）:\n' + result.stdout.strip())
    except Exception as exc:
        say(f'WinHTTP 检查失败: {exc}')
    say('PAC/自动发现与 VPN/TUN 不一定体现在 urllib 代理列表中；未发现代理不代表没有流量接管。')
    hosts_file = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/drivers/etc/hosts'
    try:
        matches = [line for line in hosts_file.read_text(errors='replace').splitlines()
                   if any(host in line.split('#', 1)[0].lower() for host in HOSTS.values())]
        say('hosts 文件相关覆盖: ' + ('; '.join(matches) if matches else '未发现'))
    except OSError as exc:
        say(f'hosts 检查失败: {exc}')


def diagnose(name, host):
    say(f'\n【{name}】 {host}')
    # DNS 本身没有可靠的跨平台超时；以后台线程加等待上限处理。
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=3)
    dns = pool.submit(socket.getaddrinfo, host, 443, 0, socket.SOCK_STREAM)
    normal = pool.submit(https, host)
    direct = pool.submit(https, host, True)
    addresses = []
    try:
        addresses = list({(a[0], a[1], a[2], a[3], a[4]): a for a in dns.result(timeout=10)}.values())
        say('DNS: ' + ', '.join(a[4][0] for a in addresses))
    except Exception as exc:
        say(f'DNS 失败或等待超时: {type(exc).__name__}: {exc}')
    results = []
    for label, future in [('默认代理策略', normal), ('强制直连', direct)]:
        try:
            result = future.result(timeout=15)
        except Exception as exc:
            result = False, f'等待超时或异常: {type(exc).__name__}'
        results.append(result)
        say(f'{label}: {"成功" if result[0] else "失败"}，{result[1]}')
    probes = []
    futures = [pool.submit(probe_address, host, a) for a in addresses[:6]]
    for future in futures:
        try:
            item = future.result(timeout=22)
        except Exception as exc:
            item = ('未知地址', '等待', str(exc))
        probes.append(item)
        say(f'逐 IP 直连 {item[0]}: {item[1]}，{item[2]}')
    pool.shutdown(wait=False)
    return results, probes, bool(addresses)


def conclusion(data):
    say('\n【自动分析】')
    results, probes, dns_ok = data['Supabase']
    normal, direct = results
    if normal[0]:
        say('本次 Supabase 默认请求已连通，未复现连接重置；这不代表登录/数据库接口权限已验证。')
    elif direct[0]:
        say('默认请求失败而直连成功：优先定位默认代理配置、代理服务或其线路；不是 Supabase 全面不可达。')
    elif not dns_ok:
        say('Supabase DNS 解析失败或超时：故障首先出现在名称解析环节。')
    elif probes and all(p[1] == 'TCP' for p in probes):
        say('所有已测试 IP 的 TCP 443 连接失败：尚未进入 HTTPS，优先排查出口线路、路由或连接拦截。')
    elif any('CERTIFICATE_VERIFY_FAILED' in p[2] for p in probes):
        say('检测到证书校验失败：检查系统时间、证书信任链或 HTTPS 检查代理；脚本未关闭证书验证。')
    elif any(p[1] == 'TLS' for p in probes):
        say('至少一个 IP 的 TCP 已通，但 TLS 握手失败：故障发生在加密握手阶段。')
        say('若错误为 10054，可能是按域名/TLS 过滤、HTTPS 安全软件、中间设备或远端重置；不能仅凭重置判定责任方。')
    elif any(p[1] == 'OK' for p in probes):
        say('逐 IP 测试可达，但 urllib 请求失败：存在请求栈、地址选择或间歇性连接差异。')
    else:
        say('见逐 IP 故障阶段；现有证据不足以唯一确定原因。')
    if probes and any(p[1] == 'OK' for p in probes) and any(p[1] != 'OK' for p in probes):
        say('不同 IP 测试结果不一致，可能是部分地址/协议线路异常或间歇故障。')
    if data['Gitee'][0][0][0] and not normal[0]:
        say('Gitee 正常而 Supabase 失败：不是整台电脑断网。')
    say('检测不修改代理、DNS、防火墙，不读取账户数据。不能自动证明是哪家运营商或哪个安全软件发出了重置。')


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(errors='replace')
    say('WAW 网络诊断 v2（一般约 10–60 秒，异常网络可能更久）')
    say(f'时间: {datetime.datetime.now().astimezone().isoformat()}')
    say(f'Python: {sys.version.split()[0]} / {ssl.OPENSSL_VERSION}')
    try:
        proxy_info()
        data = {name: diagnose(name, host) for name, host in HOSTS.items()}
        conclusion(data)
    except Exception as exc:
        say(f'诊断未完整完成: {type(exc).__name__}: {exc}')
    filename = 'WAW网络诊断_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S') + '.txt'
    base = Path(sys.executable if getattr(sys, 'frozen', False) else __file__).resolve().parent
    for directory in (base, Path(tempfile.gettempdir())):
        try:
            report = directory / filename
            report.write_text('\n'.join(LINES), encoding='utf-8-sig')
            say(f'\n报告已保存: {report}\n将此报告发给作者即可。')
            break
        except OSError:
            continue
    else:
        say('报告保存失败，请复制窗口内容。')
    if '--no-pause' not in sys.argv:
        try:
            if os.name == 'nt':
                import msvcrt
                print('\n按任意键退出...', flush=True)
                msvcrt.getwch()
            else:
                input('\n按回车退出...')
        except (EOFError, KeyboardInterrupt):
            pass


if __name__ == '__main__':
    main()
