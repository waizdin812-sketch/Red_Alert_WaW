#include <windows.h>
#include "snapshot_pool.h"

void release_sync_storage();

extern "C" __declspec(dllexport) void __cdecl duohe_shutdown() {
    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    release_sync_storage();
    duohe::release(duohe::sync);
    duohe::release(duohe::distance);
    duohe::release(duohe::geometry);
}

extern "C" __declspec(dllexport) int __cdecl duohe_initialize() { return 0; }

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
    // Do not create or join worker threads while the loader lock is held.
    (void)reason;
    return TRUE;
}
