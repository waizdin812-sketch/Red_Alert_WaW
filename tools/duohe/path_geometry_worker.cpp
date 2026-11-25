// Snapshot-only reproduction of the leaf geometry predicate at gamemd.exe
// 0x578540. It never dereferences a game object or touches game globals.
#include "snapshot_pool.h"

#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif

struct PathGeometrySnapshot {
    // Values read from the first (cell/coordinate) argument.
    int16_t coordinate_x;
    int16_t coordinate_y;
    // Values read from the map/region object (this + offsets).
    int32_t origin_x;       // +0xf4
    int32_t origin_y;       // +0x100
    int32_t lower_margin;   // +0xfc
    int32_t upper_margin;   // +0x104
    int32_t upper_extent;   // +0x108
    uint8_t adjust_enabled; // cell +0x11c if call requests adjustment, else zero
    int8_t adjust;          // signed cell +0x11b if requested, else zero
};

static bool geometry_legal(const PathGeometrySnapshot& s) {
    const int32_t x = s.coordinate_x;
    const int32_t y = s.coordinate_y;
    // x86 LEA, ADD and SHL wrap to 32 bits before signed comparisons.
    auto signed_value = [](uint32_t v) -> int64_t {
        return v <= INT32_MAX ? int64_t(v) : int64_t(v) - (int64_t(1) << 32);
    };
    const uint32_t ox = s.origin_x, oy = s.origin_y, lm = s.lower_margin;
    const uint32_t base = ox + 2 * oy;
    const int32_t diagonal = x + y;
    uint32_t adjust = static_cast<uint32_t>(s.adjust);
    if (s.adjust_enabled && diagonal < signed_value(base + 4 + adjust)) ++adjust;
    if (diagonal <= signed_value(base + adjust)) return false;
    if (diagonal > signed_value(base + 2u * s.upper_extent + 2 + adjust)) return false;
    if (x - y >= signed_value(2u * (s.upper_margin + lm) - ox)) return false;
    if (y - x >= signed_value(ox - 2 * lm)) return false;
    return true;
}

API int path_geometry_one(const PathGeometrySnapshot* input, int* output) {
    if (!input || !output) return -1;
    *output = geometry_legal(*input) ? 1 : 0;
    return 0;
}

API int path_geometry_batch(const PathGeometrySnapshot* input, uint32_t count,
                            int* output) {
    if (count && (!input || !output)) return -1;
    if (count > 1000000u) return -1;
    for (uint32_t i = 0; i < count; ++i) output[i] = geometry_legal(input[i]) ? 1 : 0;
    return 0;
}

// Explicit lane count keeps tiny, latency-sensitive calls on the serial API.
API int path_geometry_parallel(const PathGeometrySnapshot* input, uint32_t count,
                               uint32_t workers, int* output) {
    if (!workers || workers > 32 || count > 1000000 || (count && (!input || !output))) return -1;
    try {
        std::lock_guard<std::mutex> lock(duohe::batch_mutex);
        duohe::distribute(duohe::geometry, count, workers, [&](size_t first, size_t last) {
            for (size_t i = first; i < last; ++i) output[i] = geometry_legal(input[i]);
        });
        return 0;
    } catch (...) { return -2; }
}
