// Run beside duohe_sync_candidate.dll in an isolated Windows test directory.
// Exercises native loader, real threads, deterministic results and safe unload.
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <vector>
struct Facing { uint32_t target, initial; int32_t start, unused, duration; uint16_t speed, padding; };
struct Snapshot { int32_t x, y; Facing primary, secondary; uint32_t has_secondary; };
using Compute = int(__cdecl*)(const Snapshot*, size_t, uint32_t, uint32_t, uint32_t*);
using Initialize = int(__cdecl*)();
using Shutdown = void(__cdecl*)();
using Used = uint32_t(__cdecl*)();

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
