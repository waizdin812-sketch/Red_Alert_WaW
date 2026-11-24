// Snapshot-only reproduction of the leaf geometry predicate at gamemd.exe
// 0x578540. It never dereferences a game object or touches game globals.
#include <cstdint>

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
    uint8_t adjust_enabled; // +0x11c, tested when nonzero
    int8_t adjust;          // +0x11b
};

static bool geometry_legal(const PathGeometrySnapshot& s) {
    const int32_t x = s.coordinate_x;
    const int32_t y = s.coordinate_y;
    int32_t adjust = 0;
    if (s.adjust_enabled) {
        adjust = s.adjust;
        if (x + y >= s.origin_y * 2 + s.origin_x * 2 + 4 + adjust) return false;
        ++adjust;
    }
    const int32_t diagonal = x + y;
    if (diagonal <= s.origin_x * 2 + s.origin_y * 2 + adjust) return false;
    if (diagonal > s.origin_x * 2 + (s.origin_y + s.upper_extent) * 2 + 2 + adjust) return false;
    const int32_t span = (s.upper_margin + s.lower_margin) * 2 - s.origin_x;
    if (s.coordinate_x - s.coordinate_y >= span) return false;
    if (s.coordinate_y - s.coordinate_x >=
        s.origin_x - s.lower_margin * 2) return false;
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
