# Isolated 32-bit native instruction runner for generated test fixtures only.
# Invoke through SysWOW64 PowerShell; never load or execute a game executable.
$ErrorActionPreference = 'Stop'
if ([IntPtr]::Size -ne 4) { throw 'Requires 32-bit PowerShell' }
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class FixtureRunner {
    [DllImport("kernel32.dll", SetLastError=true)]
    public static extern IntPtr VirtualAlloc(IntPtr address, UIntPtr size, uint type, uint protect);
    [DllImport("kernel32.dll", SetLastError=true)]
    public static extern bool VirtualFree(IntPtr address, UIntPtr size, uint type);
    [UnmanagedFunctionPointer(CallingConvention.Cdecl)]
    public delegate void Entry();
    public static void Run(int address) {
        ((Entry)Marshal.GetDelegateForFunctionPointer(new IntPtr(address), typeof(Entry)))();
    }
}
'@
$fixtures = [Console]::In.ReadToEnd() | ConvertFrom-Json
$results = @()
foreach ($fixture in $fixtures) {
    $allocated = @()
    try {
        foreach ($page in $fixture.pages) {
            $ptr = [FixtureRunner]::VirtualAlloc([IntPtr][int]$page, [UIntPtr]::new([uint32]65536), 0x3000, 0x40)
            if ($ptr.ToInt32() -ne [int]$page) { throw "Cannot allocate test page $page" }
            $allocated += $ptr
        }
        foreach ($block in $fixture.blocks) {
            $bytes = [Convert]::FromBase64String($block.data)
            [Runtime.InteropServices.Marshal]::Copy($bytes, 0, [IntPtr][int]$block.address, $bytes.Length)
        }
        [FixtureRunner]::Run([int]$fixture.entry)
        $values = @()
        foreach ($address in $fixture.reads) {
            $values += [Runtime.InteropServices.Marshal]::ReadInt32([IntPtr][int]$address)
        }
        $results += ,$values
    } finally {
        foreach ($ptr in $allocated) {
            $null = [FixtureRunner]::VirtualFree($ptr, [UIntPtr]::Zero, 0x8000)
        }
    }
}
ConvertTo-Json -InputObject $results -Compress -Depth 10
