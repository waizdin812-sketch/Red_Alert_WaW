// Experimental Syringe adapter. Disabled unless explicitly enabled in duohe.ini.
#include <windows.h>
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <mutex>
#include <vector>
#include "sync_signatures.h"
#include "snapshot_pool.h"

struct Facing { uint32_t target, initial; int32_t start, unused, duration; uint16_t speed, padding; };
struct Snapshot { int32_t x, y; Facing primary, secondary; uint32_t has_secondary; };
static_assert(sizeof(Snapshot) == 60, "worker ABI");
extern "C" int sync_compute(const Snapshot*, size_t, uint32_t, uint32_t, uint32_t*);
struct Registers { uint32_t origin, flags, edi, esi, ebp, esp, ebx, edx, ecx, eax; };
struct Handshake { int size, hooks; uint32_t checksum, exe_size, timestamp, crc; int capacity; char* message; };
struct alignas(16) Hook { uint32_t address, size; const char* name; uint32_t reserved; };
__attribute__((section(".syhks00"), used))
static Hook registrations[] = {
    {0x64DAC8, 6, "DuoheSyncPrefix", 0},
    {0x6F93BB, 6, "DuoheAutoTargetCandidates", 0}
};

extern "C" __declspec(dllexport) HRESULT __cdecl SyringeHandshake(Handshake* info) {
    if (!info || info->size < int(sizeof(Handshake))) return E_INVALIDARG;
    // Syringe calls this in its own process; never start workers here.
    return info->hooks == 2 ? S_OK : S_FALSE;
}

static bool matches(const unsigned char* actual, const unsigned char* expected, size_t size) {
    return std::memcmp(actual, expected, size) == 0;
}
static bool enabled() {
    if (reinterpret_cast<uintptr_t>(GetModuleHandleW(nullptr)) != 0x400000) return false;
    if (!matches(reinterpret_cast<unsigned char*>(0x64DAB0), sync_prefix_bytes, 24)
        || !matches(reinterpret_cast<unsigned char*>(0x64DACE), sync_prefix_bytes + 30,
                    sizeof(sync_prefix_bytes) - 30)
        || !matches(reinterpret_cast<unsigned char*>(0x4C93D0), facing_bytes, sizeof(facing_bytes))) return false;
    wchar_t path[MAX_PATH];
    const DWORD length = GetModuleFileNameW(nullptr, path, MAX_PATH);
    if (!length || length >= MAX_PATH) return false;
    wchar_t* slash = wcsrchr(path, L'\\');
    if (!slash) return false;
    const wchar_t suffix[] = L"\\duohe.ini";
    if (size_t(slash - path) + sizeof(suffix) / sizeof(wchar_t) > MAX_PATH) return false;
    std::memcpy(slash, suffix, sizeof(suffix));
    return GetPrivateProfileIntW(L"Experimental", L"EnableSyncPrefix", 0, path) == 1;
}

static bool targeting_enabled() {
    if (reinterpret_cast<uintptr_t>(GetModuleHandleW(nullptr)) != 0x400000) return false;
    if (!matches(reinterpret_cast<unsigned char*>(0x6F93BB), target_loop_bytes,
                 sizeof(target_loop_bytes))) return false;
    wchar_t path[MAX_PATH];
    const DWORD length = GetModuleFileNameW(nullptr, path, MAX_PATH);
    if (!length || length >= MAX_PATH) return false;
    wchar_t* slash = wcsrchr(path, L'\\');
    if (!slash) return false;
    const wchar_t suffix[] = L"\\duohe.ini";
    if (size_t(slash - path) + sizeof(suffix) / sizeof(wchar_t) > MAX_PATH) return false;
    std::memcpy(slash, suffix, sizeof(suffix));
    return GetPrivateProfileIntW(L"Experimental", L"EnableAutoTarget", 0, path) == 1;
}

struct TargetPoint { int16_t x, y; };
static std::vector<TargetPoint> target_points;
static bool target_points_ready = false;

static void prepare_target_points(uint32_t radius, uint32_t lanes) {
    const uint64_t side = uint64_t(radius) * 2 + 1;
    const size_t count = static_cast<size_t>(side * side);
    target_points.resize(count);
    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    duohe::distribute(duohe::targeting, count, lanes, [&](size_t first, size_t last) {
        for (size_t index = first; index < last; ++index) {
            const uint32_t row = static_cast<uint32_t>(index / side);
            const uint32_t column = static_cast<uint32_t>(index % side);
            target_points[index] = {static_cast<int16_t>(int32_t(column) - int32_t(radius)),
                                    static_cast<int16_t>(int32_t(row) - int32_t(radius))};
        }
    });
    target_points_ready = true;
}

extern "C" __declspec(dllexport) DWORD __cdecl DuoheAutoTargetCandidates(Registers* r) {
    static bool allowed = false;
    static bool initialized = false;
    if (!initialized) {
        allowed = targeting_enabled();
        initialized = true;
    }
    if (!allowed) return 0x6F93C1;

    // The hook replaces JLE at the second nested scan. Its original branch
    // skips the square scan when the saved radius is non-positive.
    const int32_t radius = *reinterpret_cast<const int32_t*>(r->esp + 0x38);
    if (radius <= 0) return 0x6F9DA1;
    if (radius > 1024) return 0x6F93C1;

    DWORD_PTR mask = 0, system_mask = 0;
    if (!GetProcessAffinityMask(GetCurrentProcess(), &mask, &system_mask)) return 0x6F93C1;
    uint32_t lanes = 0;
    while (mask && lanes < 4) { mask &= mask - 1; ++lanes; }
    if (lanes < 2) return 0x6F93C1;

    try {
        target_points_ready = false;
        prepare_target_points(static_cast<uint32_t>(radius), lanes);
        // Consume the prepared offsets without changing original traversal or
        // touching any game state on worker threads. Continue at loop head.
        const int32_t ring = *reinterpret_cast<const int32_t*>(r->esp + 0x24);
        const uint64_t side = uint64_t(radius) * 2 + 1;
        const size_t count = static_cast<size_t>(side * side);
        if (!target_points_ready || ring < -radius || ring > radius) return 0x6F93C1;
        const int32_t row = ring < 0 ? -ring : ring;
        const int32_t column = ring < 0 ? ring + radius : radius - ring;
        const int32_t offset_x = ring < 0 ? column : row;
        const int32_t offset_y = ring < 0 ? row : column;
        const size_t ordinal = size_t(offset_y + radius) * side + size_t(offset_x + radius);
        if (ordinal >= count) return 0x6F93C1;
        const TargetPoint point = target_points[ordinal];
        const int32_t vertical = *reinterpret_cast<const int32_t*>(r->esp + 0x58);
        const int32_t horizontal = *reinterpret_cast<const int32_t*>(r->esp + 0x5A);
        *reinterpret_cast<uint16_t*>(r->esp + 0x44) = static_cast<uint16_t>(horizontal + point.x);
        *reinterpret_cast<uint16_t*>(r->esp + 0x46) = static_cast<uint16_t>(vertical + point.y);
        return 0x6F93FC;
    } catch (...) {
        target_points_ready = false;
        return 0x6F93C1;
    }
}

extern "C" __declspec(dllexport) DWORD __cdecl DuoheSyncPrefix(Registers* r) {
    // The replaced instruction is JLE; handle fallback explicitly, preserving
    // the original registers and flags instead of relocating a conditional jump.
    const DWORD fallback = int32_t(r->ecx) <= 0 ? 0x64DB57 : 0x64DACE;
    // This callback is only invoked by the simulation thread. Constant static
    // initialization avoids CRT guard locks when evaluating compatibility.
    static int allowed = -1;
    if (allowed < 0) allowed = enabled() ? 1 : 0;
    if (!allowed) return fallback;
    try {
        const uint32_t array_addresses[] = {0xA83DEC, 0x8B410C, 0xA8EB44};
        const uint32_t count_addresses[] = {0xA83DF8, 0x8B4118, 0xA8EB50};
        int32_t counts[3];
        size_t total = 0;
        for (unsigned group = 0; group < 3; ++group) {
            counts[group] = *reinterpret_cast<const int32_t*>(count_addresses[group]);
            if (counts[group] < 0 || counts[group] > 100000) return fallback;
            total += size_t(counts[group]);
        }
        // Small batches have measured negative scaling; retain original code.
        // This threshold is experimental, not a verified real-game optimum.
        if (total < 4096) return fallback;
        // The launcher/renderer or the OS can restrict this process to one CPU.
        // Check the current mask before paying to collect a large snapshot.
        DWORD_PTR mask = 0, system_mask = 0;
        if (!GetProcessAffinityMask(GetCurrentProcess(), &mask, &system_mask)) return fallback;
        uint32_t lanes = 0;
        while (mask && lanes < 4) {
            mask &= mask - 1;
            ++lanes;
        }
        if (lanes < 2) return fallback;
        std::vector<Snapshot> snapshots;
        snapshots.reserve(total);
        const uint32_t frame = *reinterpret_cast<const uint32_t*>(0xA8ED84);
        for (unsigned group = 0; group < 3; ++group) {
            const auto array = *reinterpret_cast<const unsigned char* const* const*>(array_addresses[group]);
            if (counts[group] && !array) return fallback;
            for (int32_t index = 0; index < counts[group]; ++index) {
                const auto object = array[index];
                if (!object) return fallback;
                snapshots.emplace_back();
                Snapshot& row = snapshots.back();
                std::memcpy(&row.x, object + 0x9C, 8);
                std::memcpy(&row.primary, object + 0x388, sizeof(Facing));
                row.has_secondary = group == 1;
                if (row.has_secondary) std::memcpy(&row.secondary, object + 0x3A0, sizeof(Facing));
            }
        }
        uint32_t checksum = 0;
        // Workers read snapshots only. Simulation waits, and only its thread
        // commits the checksum. Remaining virtual/RNG calls run unchanged.
        if (sync_compute(snapshots.data(), snapshots.size(), frame, lanes, &checksum)) return fallback;
        *reinterpret_cast<uint32_t*>(0xAC51FC) = checksum;
        r->eax = checksum;
        return 0x64DCB3;
    } catch (...) { return fallback; }
}

