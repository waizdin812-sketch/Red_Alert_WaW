// Run beside duohe_sync_candidate.dll in an isolated Windows test directory.
// Exercises native loader, real threads, deterministic results and safe unload.
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <algorithm>
struct Facing { uint32_t target, initial; int32_t start, unused, duration; uint16_t speed, padding; };
struct Snapshot { int32_t x, y; Facing primary, secondary; uint32_t has_secondary; };
using Compute = int(__cdecl*)(const Snapshot*, size_t, uint32_t, uint32_t, uint32_t*);
using Initialize = int(__cdecl*)();
using Shutdown = void(__cdecl*)();
using Used = uint32_t(__cdecl*)();

#ifdef TEST_UNIFIED
#include "path_geometry.h"

struct TargetThreadContext { std::vector<DWORD>* thread_ids; };

static void __cdecl record_target_thread(void* opaque, size_t index) {
    auto& context = *static_cast<TargetThreadContext*>(opaque);
    (*context.thread_ids)[index] = GetCurrentThreadId();
}

static bool check_target_dispatch(HMODULE module) {
    using ParallelFor = int(__cdecl*)(size_t, uint32_t, void(__cdecl*)(void*, size_t), void*);
    auto parallel_for = reinterpret_cast<ParallelFor>(GetProcAddress(module, "duohe_parallel_for"));
    if (!parallel_for) return false;
    std::vector<DWORD> thread_ids(8192);
    TargetThreadContext context{ &thread_ids };
    if (!parallel_for(thread_ids.size(), 4, record_target_thread, &context)) return false;
    std::sort(thread_ids.begin(), thread_ids.end());
    return std::unique(thread_ids.begin(), thread_ids.end()) - thread_ids.begin() >= 2;
}

static bool check_geometry(HMODULE module) {
    using Batch = int(__cdecl*)(const PathGeometrySnapshot*, uint32_t, int*);
    using Parallel = int(__cdecl*)(const PathGeometrySnapshot*, uint32_t, uint32_t, int*);
    auto serial = reinterpret_cast<Batch>(GetProcAddress(module, "path_geometry_batch"));
    auto parallel = reinterpret_cast<Parallel>(GetProcAddress(module, "path_geometry_parallel"));
    if (!serial || !parallel) return false;
    std::vector<PathGeometrySnapshot> cells(4097);
    for (size_t i = 0; i < cells.size(); ++i)
        cells[i] = {int16_t(i % 17), int16_t(i % 23), 4, 4, 0, 20, 4,
                    uint8_t(i % 2), int8_t(int(i % 7) - 3)};
    std::vector<int> expected(cells.size()), actual(cells.size(), -1);
    if (serial(cells.data(), cells.size(), expected.data())) return false;
    for (unsigned lanes : {4u, 1u, 8u, 2u}) {
        std::fill(actual.begin(), actual.end(), -1);
        if (parallel(cells.data(), cells.size(), lanes, actual.data()) || actual != expected)
            return false;
    }
    return parallel(nullptr, 0, 4, nullptr) == 0 &&
           parallel(cells.data(), cells.size(), 0, actual.data()) == -1;
}
#endif

int main() {
    std::vector<Snapshot> rows(12000);
    for (size_t i = 0; i < rows.size(); ++i) {
        rows[i] = {int32_t(i * 17), -int32_t(i * 31),
            {uint32_t(i * 997), uint32_t(i * 3), -1, 0, 5, 3, 0},
            {uint32_t(i * 119), uint32_t(i * 7), 50, 0, 100, 7, 0}, uint32_t(i % 2)};
    }
    for (unsigned cycle = 0; cycle < 5; ++cycle) {
#ifdef TEST_UNIFIED
        HMODULE module = LoadLibraryW(L".\\duohe.dll");
#else
        HMODULE module = LoadLibraryW(L".\\duohe_sync_candidate.dll");
#endif
        if (!module) { std::printf("LoadLibrary failed: %lu\n", GetLastError()); return 1; }
        auto compute = reinterpret_cast<Compute>(GetProcAddress(module, "sync_compute"));
        auto initialize = reinterpret_cast<Initialize>(GetProcAddress(module, "sync_initialize"));
#ifdef TEST_UNIFIED
        auto shutdown = reinterpret_cast<Shutdown>(GetProcAddress(module, "duohe_shutdown"));
#else
        auto shutdown = reinterpret_cast<Shutdown>(GetProcAddress(module, "sync_shutdown"));
#endif
        auto used = reinterpret_cast<Used>(GetProcAddress(module, "sync_workers_used"));
        if (!compute || !initialize || !shutdown || !used || initialize()) return 2;
        uint32_t reference = 0;
        if (compute(rows.data(), rows.size(), 100, 1, &reference)) return 3;
        for (unsigned repeat = 0; repeat < 100; ++repeat) {
            uint32_t actual = 0;
            if (compute(rows.data(), rows.size(), 100, 4, &actual) || actual != reference || used() != 4) return 4;
        }
#ifdef TEST_UNIFIED
        if (!check_geometry(module) || !check_target_dispatch(module)) return 8;
#endif
        shutdown();
        shutdown();
#ifdef TEST_UNIFIED
        // Lazy restart after shutdown must also be reclaimed on the next shutdown.
        if (used() || compute(rows.data(), rows.size(), 100, 4, &reference)) return 6;
        shutdown();
        if (used()) return 7;
#endif
        if (!FreeLibrary(module)) return 5;
        std::printf("cycle %u: checksum %08x, four worker lanes, shutdown and unload OK\n", cycle, reference);
    }
    return 0;
}
