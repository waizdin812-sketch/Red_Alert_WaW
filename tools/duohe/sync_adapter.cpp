// Experimental Syringe adapter. Disabled unless explicitly enabled in duohe.ini.
#include <windows.h>
#include <cstdint>
#include <cstring>
#include <vector>
#include "sync_signatures.h"

struct Facing { uint32_t target, initial; int32_t start, unused, duration; uint16_t speed, padding; };
struct Snapshot { int32_t x, y; Facing primary, secondary; uint32_t has_secondary; };
static_assert(sizeof(Snapshot) == 60, "worker ABI");
extern "C" int sync_compute(const Snapshot*, size_t, uint32_t, uint32_t, uint32_t*);
struct Registers { uint32_t origin, flags, edi, esi, ebp, esp, ebx, edx, ecx, eax; };
struct Handshake { int size, hooks; uint32_t checksum, exe_size, timestamp, crc; int capacity; char* message; };
struct alignas(16) Hook { uint32_t address, size; const char* name; uint32_t reserved; };
__attribute__((section(".syhks00"), used))
static Hook registration = {0x64DAC8, 6, "DuoheSyncPrefix", 0};

extern "C" __declspec(dllexport) HRESULT __cdecl SyringeHandshake(Handshake* info) {
    if (!info || info->size < int(sizeof(Handshake))) return E_INVALIDARG;
    // Syringe calls this in its own process; never start workers here.
    return info->exe_size == 6479872 && info->timestamp == 1004491854
        && info->crc == 0x5E0BB5BF && info->hooks == 1 ? S_OK : S_FALSE;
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
