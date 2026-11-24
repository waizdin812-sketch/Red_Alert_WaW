// Candidate kernel only: no game hooks, pointers, RNG calls or global writes.
#include <algorithm>
#include <atomic>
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

class Pool {
    std::mutex api_mutex, mutex;
    std::condition_variable work, done;
    std::vector<std::thread> threads;
    std::vector<uint32_t> values;
    const Snapshot* rows = nullptr;
    size_t size = 0, epoch = 0;
    uint32_t frame = 0, active = 0, finished = 0;
    bool stop = false;
    std::atomic<uint32_t> used{0};

    void calculate(uint32_t id, uint32_t lanes) {
        const size_t first = size * id / lanes, last = size * (id + 1) / lanes;
        for (size_t i = first; i < last; ++i) values[i] = contribution(rows[i], frame);
        if (last > first) used.fetch_add(1, std::memory_order_relaxed);
    }
    void worker(uint32_t id) {
        size_t seen = 0;
        std::unique_lock<std::mutex> lock(mutex);
        for (;;) {
            work.wait(lock, [&] { return stop || epoch != seen; });
            if (stop) return;
            seen = epoch;
            const uint32_t lanes = active;
            if (id >= lanes) continue;
            lock.unlock();
            calculate(id, lanes);
            lock.lock();
            if (++finished == active - 1) done.notify_one();
        }
    }
public:
    ~Pool() {
        { std::lock_guard<std::mutex> lock(mutex); stop = true; }
        work.notify_all();
        for (auto& t : threads) t.join();
    }
    uint32_t workers_used() const { return used.load(); }
    int compute(const Snapshot* data, size_t count, uint32_t tick, uint32_t lanes, uint32_t* out) {
        if (!out || (!data && count) || !lanes || lanes > 32 || count > 10000000) return -1;
        std::lock_guard<std::mutex> api_lock(api_mutex);
        used = 0;
        if (!count) { *out = 0; return 0; }
        lanes = std::min(lanes, uint32_t(count));
        {
            std::lock_guard<std::mutex> lock(mutex);
            while (threads.size() + 1 < lanes) {
                const uint32_t id = uint32_t(threads.size() + 1);
                threads.emplace_back([this, id] { worker(id); });
            }
            values.resize(count);
            rows = data; size = count; frame = tick; active = lanes; finished = 0;
            ++epoch;
        }
        work.notify_all();
        calculate(0, lanes);
        if (lanes > 1) {
            std::unique_lock<std::mutex> lock(mutex);
            done.wait(lock, [&] { return finished == active - 1; });
        }
        uint32_t checksum = 0;
        for (uint32_t value : values) checksum = ((checksum << 1) | (checksum >> 31)) + value;
        *out = checksum;
        return 0;
    }
};

// No pool destructor is registered with the CRT. Hosts must explicitly stop
// workers before FreeLibrary, outside DllMain and the loader lock. The pointer
// remains allocated during process termination; the OS reclaims its resources.
static std::mutex lifecycle;
static Pool* pool = nullptr;
DUOHE_API int sync_initialize() {
    try {
        std::lock_guard<std::mutex> lock(lifecycle);
        if (!pool) pool = new Pool;
        return 0;
    } catch (...) { return -2; }
}
DUOHE_API void sync_shutdown() {
    std::lock_guard<std::mutex> lock(lifecycle);
    delete pool;
    pool = nullptr;
}
DUOHE_API int sync_compute(const Snapshot* rows, size_t count, uint32_t frame, uint32_t workers, uint32_t* output) {
    try {
        std::lock_guard<std::mutex> lock(lifecycle);
        if (!pool) pool = new Pool;
        return pool->compute(rows, count, frame, workers, output);
    }
    catch (...) { return -2; }
}
DUOHE_API uint32_t sync_workers_used() {
    std::lock_guard<std::mutex> lock(lifecycle);
    return pool ? pool->workers_used() : 0;
}
DUOHE_API uint32_t sync_contribution(const Snapshot* row, uint32_t frame) {
    return contribution(*row, frame);
}
