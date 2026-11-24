using System;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Windows.Forms;
namespace TSMapEditor.Rendering;
internal static class WawEmbeddedHost
{
    [DllImport("user32.dll", SetLastError = true)]
    private static extern IntPtr SetParent(IntPtr child, IntPtr parent);
    [DllImport("user32.dll")] private static extern bool IsWindow(IntPtr hwnd);
    [DllImport("user32.dll")] private static extern bool GetClientRect(IntPtr hwnd, out Rect rect);
    [DllImport("user32.dll")] private static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] private static extern IntPtr GetAncestor(IntPtr hwnd, uint flags);
    [DllImport("user32.dll")] private static extern IntPtr SendMessage(IntPtr hwnd, uint message, IntPtr wparam, IntPtr lparam);
    [DllImport("user32.dll", EntryPoint = "GetWindowLongPtrW")] private static extern IntPtr GetWindowLongPtr(IntPtr hwnd, int index);
    [DllImport("user32.dll", EntryPoint = "SetWindowLongPtrW")] private static extern IntPtr SetWindowLongPtr(IntPtr hwnd, int index, IntPtr value);
    [DllImport("user32.dll")] private static extern bool MoveWindow(IntPtr hwnd, int x, int y, int width, int height, bool repaint);
    [DllImport("user32.dll")] private static extern bool ShowWindow(IntPtr hwnd, int command);
    [StructLayout(LayoutKind.Sequential)]
    private struct Rect { public int Left, Top, Right, Bottom; }
    private static Form form;
    private static IntPtr parent;
    private static Process owner;
    private static long nextCheck;
    private static bool active;
    private static int width, height;
    public static bool Enabled => long.TryParse(Environment.GetEnvironmentVariable("WAW_EDITOR_PARENT_HWND"), out var value) && value != 0;
    public static void Attach(IntPtr hwnd)
    {
        if (!Enabled) return;
        parent = new IntPtr(long.Parse(Environment.GetEnvironmentVariable("WAW_EDITOR_PARENT_HWND")));
        owner = Process.GetProcessById(int.Parse(Environment.GetEnvironmentVariable("WAW_EDITOR_PARENT_PID")));
        if (!IsWindow(parent) || owner.HasExited) Environment.Exit(0);
        form = (Form)Control.FromHandle(hwnd);
        // Preserve MonoGame/IME handles: managed TopLevel changes recreate them.
        var style = GetWindowLongPtr(hwnd, -16).ToInt64();
        SetWindowLongPtr(hwnd, -16, new IntPtr((style & ~0x80CF0000L) | 0x46000000L));
        SetWindowLongPtr(hwnd, -20, new IntPtr(GetWindowLongPtr(hwnd, -20).ToInt64() & ~0x00040000L));
        Marshal.SetLastPInvokeError(0);
        SetParent(hwnd, parent);
        if (Marshal.GetLastPInvokeError() != 0)
            throw new System.ComponentModel.Win32Exception(Marshal.GetLastPInvokeError());
        Resize();
        ShowWindow(hwnd, 5);
        Console.WriteLine("WAW_EDITOR_READY");
        Console.Out.Flush();
    }
    private static void Resize()
    {
        if (!GetClientRect(parent, out var rect)) return;
        int newWidth = Math.Max(1, rect.Right), newHeight = Math.Max(1, rect.Bottom);
        if (width == newWidth && height == newHeight) return;
        width = newWidth; height = newHeight;
        MoveWindow(form.Handle, 0, 0, width, height, true);
    }
    public static void Update()
    {
        if (form == null || Environment.TickCount64 < nextCheck) return;
        nextCheck = Environment.TickCount64 + 100;
        if (!IsWindow(parent) || owner.HasExited) Environment.Exit(0);
        // A child Form does not receive top-level activation automatically.
        bool focused = GetForegroundWindow() == GetAncestor(parent, 2);
        if (focused != active)
        {
            active = focused;
            SendMessage(form.Handle, 0x0006, focused ? new IntPtr(1) : IntPtr.Zero, IntPtr.Zero);
        }
        Resize();
    }
}
