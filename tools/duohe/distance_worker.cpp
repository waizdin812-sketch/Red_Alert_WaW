// Exact current-engine table-sqrt distance, operating only on immutable inputs.
#include <algorithm>
#include "snapshot_pool.h"
#include <condition_variable>
#include <cstdint>
#include <cstddef>
#include <mutex>
#include <thread>
#include <vector>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
struct Vector { int32_t x, y, z; };
struct Distance { uint32_t low, high, sqrt_bits; };

static Distance calculate(const Vector& v, uint16_t control, const uint32_t* table) {
    double squared;
    uint32_t bits;
    int64_t integer;
    // The batch owns an empty, masked x87 environment. Reload only when the
    // requested square/sqrt rounding differs from the conversion control.
    if (control != 0xE7F) asm volatile("fldcw %0" : : "m"(control));
    asm volatile(
        "fildl %3; fildl %2; fildl %1; fld %%st(0); fmul %%st(1);"
        "fld %%st(2); fmul %%st(3); faddp; fld %%st(3); fmul %%st(4);"
        "faddp; fstpl %0; fstp %%st(0); fstp %%st(0); fstp %%st(0)"
        : "=m"(squared) : "m"(v.x), "m"(v.y), "m"(v.z) : "st");
    if (squared == 0) bits = 0;
    else {
        asm volatile("fldl %1; fstps %0" : "=m"(bits) : "m"(squared) : "st");
        int exponent = int(bits >> 23) - 127;
        uint32_t mantissa = bits & 0x7FFFFF;
        if (exponent & 1) mantissa |= 0x800000;
        // Positive integer-vector lengths have a nonnegative exponent.
        bits = table[mantissa >> 10] + (uint32_t(exponent / 2 + 127) << 23);
    }
    const uint16_t conversion_control = 0xE7F;
    if (control != conversion_control) asm volatile("fldcw %0" : : "m"(conversion_control));
    asm volatile("flds %1; fistpll %0" : "=m"(integer) : "m"(bits) : "st");
    return {uint32_t(integer), uint32_t(uint64_t(integer) >> 32), bits};
}

static bool valid_control(uint16_t control) {
    return (control & 0x3F) == 0x3F && (control & 0x300) != 0x100;
}
static void calculate_range(const Vector* rows, size_t count, uint16_t control,
                            const uint32_t* table, Distance* output) {
    // Preserve the full x87 register stack once per chunk, including live
    // caller registers. fnsave resets status and leaves an empty worker stack.
    unsigned char environment[108];
    asm volatile("fnsave %0; fldcw %1" : "=m"(environment) : "m"(control) : "memory");
    for (size_t i=0; i<count; ++i) output[i]=calculate(rows[i],control,table);
    asm volatile("frstor %0" : : "m"(environment) : "memory");
}

API int distance_one(const Vector* value, uint16_t control, const uint32_t* table, Distance* output) {
    if (!value || !table || !output || !valid_control(control)) return -1;
    calculate_range(value,1,control,table,output);
    return 0;
}

API int distance_batch(const Vector* rows, size_t count, uint16_t control,
                       const uint32_t* table, uint32_t workers, Distance* output) {
    try {
        std::lock_guard<std::mutex> lock(duohe::batch_mutex);
        duohe::used[duohe::distance] = 0;
        if (!workers || workers > 32 || count > 1000000 || !valid_control(control)
            || (count && (!rows || !table || !output))) return -1;
        duohe::distribute(duohe::distance, count, workers, [&](size_t first, size_t last) {
            calculate_range(rows + first, last - first, control, table, output + first);
        });
        return 0;
    } catch (...) { return -2; }
}
API void distance_shutdown() {
    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    duohe::release(duohe::distance);
}
API uint32_t distance_workers_used() {
    std::lock_guard<std::mutex> lock(duohe::batch_mutex);
    return duohe::used[duohe::distance];
}
