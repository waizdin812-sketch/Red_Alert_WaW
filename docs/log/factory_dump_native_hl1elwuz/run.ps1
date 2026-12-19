param([string]$Root)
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
