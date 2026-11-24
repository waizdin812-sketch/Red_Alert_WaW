// Exact current-engine table-sqrt distance, operating only on immutable inputs.
#include <algorithm>
#include <atomic>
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

class DistancePool {
    std::mutex mutex;
    std::condition_variable ready, done;
    std::vector<std::thread> threads;
    const Vector* rows = nullptr;
    const uint32_t* table = nullptr;
    Distance* output = nullptr;
    size_t count = 0, epoch = 0;
    uint16_t control = 0;
    uint32_t lanes = 0, completed = 0;
    bool stopping = false;
    std::atomic<uint32_t> used{0};
    void chunk(uint32_t index) {
        size_t first = count * index / lanes, end = count * (index + 1) / lanes;
        calculate_range(rows+first,end-first,control,table,output+first);
        if (end > first) ++used;
    }
    void worker(uint32_t index) {
        size_t seen = 0;
        std::unique_lock<std::mutex> lock(mutex);
        for (;;) {
            ready.wait(lock, [&] { return stopping || seen != epoch; });
            if (stopping) return;
            seen = epoch;
            if (index >= lanes) continue;
            lock.unlock(); chunk(index); lock.lock();
            if (++completed == lanes - 1) done.notify_one();
        }
    }
public:
    ~DistancePool() {
        { std::lock_guard<std::mutex> lock(mutex); stopping = true; }
        ready.notify_all();
        for (auto& t : threads) t.join();
    }
    uint32_t workers_used() const { return used.load(); }
    int run(const Vector* data, size_t size, uint16_t cw, const uint32_t* lookup,
            uint32_t workers, Distance* result) {
        used = 0;
        if (!workers || workers > 32 || size > 1000000 || !valid_control(cw)) return -1;
        if (!size) return 0;
        if (!data || !lookup || !result) return -1;
        workers = std::min(workers, uint32_t(size));
        {
            std::lock_guard<std::mutex> lock(mutex);
            while (threads.size() + 1 < workers) {
                uint32_t index = uint32_t(threads.size() + 1);
                threads.emplace_back([this,index] { worker(index); });
            }
            rows=data; count=size; control=cw; table=lookup; output=result;
            lanes=workers; completed=0; ++epoch;
        }
        ready.notify_all(); chunk(0);
        std::unique_lock<std::mutex> lock(mutex);
        done.wait(lock,[&] { return completed == lanes - 1; });
        return 0;
    }
};
static std::mutex lifecycle;
static DistancePool* pool = nullptr;
API int distance_batch(const Vector* rows, size_t count, uint16_t control,
                       const uint32_t* table, uint32_t workers, Distance* output) {
    try {
        std::lock_guard<std::mutex> lock(lifecycle);
        if (!pool) pool = new DistancePool;
        return pool->run(rows,count,control,table,workers,output);
    } catch (...) { return -2; }
}
API void distance_shutdown() {
    std::lock_guard<std::mutex> lock(lifecycle); delete pool; pool=nullptr;
}
API uint32_t distance_workers_used() {
    std::lock_guard<std::mutex> lock(lifecycle); return pool ? pool->workers_used() : 0;
}
