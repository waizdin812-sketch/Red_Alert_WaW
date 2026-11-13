"""Run the dump primitive in an isolated native x86 PowerShell process."""
import hashlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path

from prototype_factory_ring_dump import payload, IAT

PS = r'''param([string]$Root)
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
public static class NativeDumpProbe {
 [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr VirtualAlloc(IntPtr a, UIntPtr n, uint t, uint p);
 [DllImport("kernel32.dll")] static extern bool VirtualFree(IntPtr a, UIntPtr n, uint t);
 [DllImport("kernel32.dll", CharSet=CharSet.Ansi)] static extern IntPtr GetModuleHandle(string n);
 [DllImport("kernel32.dll", CharSet=CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr m, string n);
 [UnmanagedFunctionPointer(CallingConvention.Cdecl)] delegate void RunCode();
 public static void Run(string root) {
  if(IntPtr.Size != 4) throw new Exception("Requires x86 host");
  IntPtr memory = VirtualAlloc(new IntPtr(0x20000000), new UIntPtr(0x20000), 0x3000, 0x40);
  if(memory != new IntPtr(0x20000000)) throw new Exception("Fixed test allocation unavailable");
  try {
   byte[] code = File.ReadAllBytes(Path.Combine(root,"code.bin"));
   byte[] data = File.ReadAllBytes(Path.Combine(root,"input.bin"));
   byte[] name = System.Text.Encoding.ASCII.GetBytes("WAW_FACTORY_00000000_00000000.bin\0");
   Marshal.Copy(code,0,memory,code.Length);
   Marshal.Copy(name,0,new IntPtr(0x20002000),name.Length);
   Marshal.Copy(data,0,new IntPtr(0x20003000),data.Length);
   string[] exports = {"CreateFileA","WriteFile","FlushFileBuffers","CloseHandle","GetLastError","SetLastError","GetCurrentProcessId","GetTickCount"};
   IntPtr kernel = GetModuleHandle("kernel32.dll");
   for(int i=0;i<exports.Length;i++) {
    IntPtr proc = GetProcAddress(kernel,exports[i]);
    if(proc == IntPtr.Zero) throw new Exception("Missing API: " + exports[i]);
    Marshal.WriteIntPtr(new IntPtr(0x20006000+i*4),proc);
   }
   Environment.CurrentDirectory = root;
   RunCode invoke = (RunCode)Marshal.GetDelegateForFunctionPointer(memory,typeof(RunCode));
   invoke();
   Console.WriteLine("Native x86 dump returned; PID=" + System.Diagnostics.Process.GetCurrentProcess().Id);
  } finally { VirtualFree(memory,UIntPtr.Zero,0x8000); }
 }
}
'@
[NativeDumpProbe]::Run($Root)
'''


def main():
    root = Path(tempfile.mkdtemp(prefix='factory_dump_native_', dir=Path('log').resolve()))
    names = dict(create='CreateFileA', write='WriteFile', flush='FlushFileBuffers',
                 close='CloseHandle', get_error='GetLastError', set_error='SetLastError',
                 pid='GetCurrentProcessId', ticks='GetTickCount')
    assert list(IAT) == list(names)
    imports = {name: 0x20006000 + i * 4 for i, name in enumerate(names)}
    data = bytes(range(256)) * 3
    (root / 'input.bin').write_bytes(data)
    (root / 'code.bin').write_bytes(payload(0x20000000, 0x20002000,
        0x20003000, len(data), 0x20005000, unique_name=True, iat=imports))
    script = root / 'run.ps1'
    script.write_text(PS, encoding='utf-8-sig')
    host = Path(r'C:\Windows\SysWOW64\WindowsPowerShell\v1.0\powershell.exe')
    result = subprocess.run([str(host), '-NoProfile', '-NonInteractive',
        '-ExecutionPolicy', 'Bypass', '-File', str(script), '-Root', str(root)],
        capture_output=True, text=True, timeout=45)
    (root / 'stdout.txt').write_text(result.stdout, encoding='utf-8')
    (root / 'stderr.txt').write_text(result.stderr, encoding='utf-8')
    if result.returncode:
        raise RuntimeError(f'Native probe failed ({result.returncode}): {result.stderr}')
    files = list(root.glob('WAW_FACTORY_*.bin'))
    assert len(files) == 1, files
    assert files[0].read_bytes() == data
    pid = int(files[0].stem.split('_')[2], 16)
    assert f'PID={pid}' in result.stdout
    report = dict(host=str(host), native_x86=True, returncode=result.returncode,
        output=str(files[0]), bytes_written=len(data), sha256=hashlib.sha256(data).hexdigest(),
        stdout=result.stdout.strip(), limitations=[
            'Native dump primitive only, with relocated test IAT; not the whole candidate EXE.',
            'No game SYNC, NP2, multiplayer or original diagnostic crash executed.',
            'Register/LastError preservation tested separately by CPU emulation, not this harness.'])
    (root / 'result.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    Path('log/re_factory_dump_windows_20261113.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
