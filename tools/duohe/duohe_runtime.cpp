#include <windows.h>
#include <atomic>
#include <mutex>

extern "C" void sync_shutdown();
extern "C" void distance_shutdown();

static std::mutex lifecycle;
static bool stopped = false;

extern "C" __declspec(dllexport) void __cdecl duohe_shutdown() {
    std::lock_guard<std::mutex> lock(lifecycle);
    if (stopped) return;
    stopped = true;
    sync_shutdown();
    distance_shutdown();
}

extern "C" __declspec(dllexport) int __cdecl duohe_initialize() {
    std::lock_guard<std::mutex> lock(lifecycle);
    stopped = false;
    return 0;
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
    // Do not create or join worker threads while the loader lock is held.
    (void)reason;
    return TRUE;
}
