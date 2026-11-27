#include <windows.h>
#include <algorithm>
#include <cstring>
#include <cwchar>
#include "snapshot_pool.h"

void release_sync_storage();

extern "C" __declspec(dllexport) void __cdecl duohe_shutdown() {
    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    release_sync_storage();
    duohe::release(duohe::sync);
    duohe::release(duohe::distance);
    duohe::release(duohe::geometry);
    duohe::release(duohe::targeting);
}

extern "C" __declspec(dllexport) int __cdecl duohe_initialize() { return 0; }

using TargetCandidateCallback = void (__cdecl *)(void*, size_t);

static bool target_workers_enabled() {
    static bool initialized = false;
    static bool enabled = false;
    if (initialized) return enabled;
    initialized = true;
    wchar_t path[MAX_PATH];
    const DWORD length = GetModuleFileNameW(nullptr, path, MAX_PATH);
    if (!length || length >= MAX_PATH) return false;
    wchar_t* slash = wcsrchr(path, L'\\');
    if (!slash) return false;
    const wchar_t suffix[] = L"\\duohe.ini";
    if (size_t(slash - path) + sizeof(suffix) / sizeof(wchar_t) > MAX_PATH) return false;
    std::memcpy(slash, suffix, sizeof(suffix));
    enabled = GetPrivateProfileIntW(L"Experimental", L"EnableAutoTarget", 0, path) == 1;
    return enabled;
}

extern "C" __declspec(dllexport) int __cdecl duohe_parallel_for(
    size_t count, uint32_t lanes, TargetCandidateCallback callback, void* context) {
    if (!target_workers_enabled() || !count || !callback || lanes < 2 || lanes > 4)
        return 0;

    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    lanes = std::min(lanes, static_cast<uint32_t>(count));
    if (lanes < 2)
        return 0;

    duohe::distribute(duohe::targeting, count, lanes, [&](size_t first, size_t last) {
        for (size_t index = first; index < last; ++index)
            callback(context, index);
    });
    return 1;
}

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
    // Do not create or join worker threads while the loader lock is held.
    (void)reason;
    return TRUE;
}
