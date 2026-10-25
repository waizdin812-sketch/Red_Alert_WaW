"""Windows interface metrics, using structured PowerShell output."""
import base64
import json
import subprocess


def _powershell(script):
    script = "$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.Encoding]::UTF8; " + script
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    result = subprocess.run(
        ['powershell.exe', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8',
        errors='replace', timeout=45, creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or 'Windows 网络命令执行失败')
    return result.stdout.lstrip(chr(0xfeff)).strip()


def list_adapter_metrics():
    output = _powershell(
        '$rows = @(foreach ($a in (Get-NetAdapter -IncludeHidden)) { '
        '$ips = @(Get-NetIPAddress -InterfaceIndex $a.ifIndex -ErrorAction SilentlyContinue); '
        '$interfaces = @(Get-NetIPInterface -InterfaceIndex $a.ifIndex -ErrorAction SilentlyContinue); '
        'if ($interfaces.Count -eq 0) { '
        '[pscustomobject]@{Index=[int]$a.ifIndex; Name=$a.Name; Description=$a.InterfaceDescription; '
        'Status=[string]$a.Status; Family=""; Addresses=""; Metric=$null; Automatic=""} '
        '} else { foreach ($i in $interfaces) { '
        '[pscustomobject]@{Index=[int]$a.ifIndex; Name=$a.Name; Description=$a.InterfaceDescription; '
        'Status=[string]$a.Status; Family=[string]$i.AddressFamily; '
        'Addresses=(@($ips | Where-Object {$_.AddressFamily -eq $i.AddressFamily} | '
        'ForEach-Object {$_.IPAddress}) -join ", "); '
        'Metric=[int]$i.InterfaceMetric; Automatic=[string]$i.AutomaticMetric} '
        '} } }); ConvertTo-Json -InputObject $rows -Compress -Depth 3')
    return sorted(json.loads(output), key=lambda row: (row['Index'], row['Family']))


def set_adapter_metric(index, family, metric, automatic=False):
    index, metric = int(index), int(metric)
    if index < 1 or family not in ('IPv4', 'IPv6') or not 1 <= metric <= 9999:
        raise ValueError('网卡、协议或跃点数无效（手动跃点数范围为 1～9999）')
    command = ('Set-NetIPInterface -InterfaceIndex %d -AddressFamily %s '
               '-AutomaticMetric %s' % (index, family, 'Enabled' if automatic else 'Disabled'))
    if not automatic:
        command += ' -InterfaceMetric %d' % metric
    _powershell(command + ' -ErrorAction Stop')
