// Candidate kernel only: no game hooks, pointers, RNG calls or global writes.
#include <algorithm>
#include "snapshot_pool.h"
#include <condition_variable>
#include <cstddef>
#include <cstdint>
#include <mutex>
#include <thread>
#include <vector>

#ifdef _WIN32
#define DUOHE_API extern "C" __declspec(dllexport)
#else
#define DUOHE_API extern "C"
#endif

struct Facing {
    uint32_t target, initial;
    int32_t start, unused, duration;
    uint16_t speed, padding;
};
struct Snapshot {
    int32_t x, y;
    Facing primary, secondary;
    uint32_t has_secondary;
};
static_assert(sizeof(Facing) == 24 && sizeof(Snapshot) == 60, "snapshot ABI");

static int64_t signed32(uint32_t x) {
    return x < 0x80000000u ? int64_t(x) : int64_t(x) - 0x100000000ll;
}
static int32_t signed16(uint32_t x) {
    x &= 65535;
    return x < 32768 ? int32_t(x) : int32_t(x) - 65536;
}
static uint32_t facing(const Facing& f, uint32_t frame) {
    const int32_t speed = signed16(f.speed);
    if (speed <= 0) return f.target;
    int64_t remaining = f.duration;
    if (f.start != -1) {
        const int64_t elapsed = signed32(frame - uint32_t(f.start));
        if (elapsed >= f.duration) return f.target;
        remaining = signed32(uint32_t(int64_t(f.duration) - elapsed));
    }
    if (!remaining) return f.target;
    const int32_t delta = signed16(f.target - f.initial);
    const int32_t steps = signed16(uint32_t((delta < 0 ? -delta : delta) / speed));
    if (steps <= 0) return f.target;
    const int64_t correction = int64_t(delta / steps) * remaining;
    return (f.target & 0xFFFF0000u) | ((f.target - uint32_t(correction)) & 65535);
}
static uint32_t contribution(const Snapshot& s, uint32_t frame) {
    auto angle = [frame](const Facing& f) { return (((facing(f, frame) >> 7) + 1) >> 1) & 255; };
    return uint32_t(s.x / 10) + (uint32_t(s.y / 10) << 16) + angle(s.primary)
           + (s.has_secondary ? angle(s.secondary) : 0);
}

// Reuse the contribution buffer under the batch lock. Reduction is ordered.
static std::vector<uint32_t> values;
void release_sync_storage() { std::vector<uint32_t>().swap(values); }

DUOHE_API int sync_initialize() { return 0; }

DUOHE_API void sync_shutdown() {
    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    release_sync_storage();
    duohe::release(duohe::sync);
}
DUOHE_API int sync_compute(const Snapshot* rows, size_t count, uint32_t frame,
                           uint32_t workers, uint32_t* output) {
    if (!output || (!rows && count) || !workers || workers > 32 || count > 10000000) return -1;
    try {
        std::lock_guard<std::mutex> lock(duohe::batch_mutex);
        uint32_t checksum = 0;
        auto fold = [&](uint32_t value) { checksum = ((checksum << 1) | (checksum >> 31)) + value; };
        if (workers == 1 || count <= 1) {
            for (size_t i = 0; i < count; ++i) fold(contribution(rows[i], frame));
            duohe::used[duohe::sync] = count ? 1 : 0;
        } else {
            values.resize(count);
            duohe::distribute(duohe::sync, count, workers, [&](size_t first, size_t last) {
                for (size_t i = first; i < last; ++i) values[i] = contribution(rows[i], frame);
            });
            for (uint32_t value : values) fold(value);
        }
        *output = checksum;
        return 0;
    } catch (...) { return -2; }
}
DUOHE_API uint32_t sync_workers_used() {
    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    return duohe::used[duohe::sync];
}
DUOHE_API uint32_t sync_contribution(const Snapshot* row, uint32_t frame) {
    return contribution(*row, frame);
}
