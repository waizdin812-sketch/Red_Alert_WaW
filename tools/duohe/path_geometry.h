#pragma once
#include <cstdint>

// Fixed x86 C ABI. The snapshot producer resolves the call's adjustment switch:
// when the second game argument is zero, set BOTH adjustment fields to zero.
// Otherwise copy them independently, including adjust when the cell flag is zero.
struct PathGeometrySnapshot {
    int16_t coordinate_x, coordinate_y;     // cell +0x24, +0x26
    int32_t origin_x, origin_y;             // map +0xf4, +0x100
    int32_t lower_margin, upper_margin;     // map +0xfc, +0x104
    int32_t upper_extent;                   // map +0x108
    uint8_t adjust_enabled;                 // cell +0x11c
    int8_t adjust;                          // cell +0x11b
};
static_assert(sizeof(PathGeometrySnapshot) == 28, "geometry snapshot ABI");
