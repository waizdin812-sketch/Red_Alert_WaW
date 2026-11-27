// All exported batch and lifecycle calls hold batch_mutex until their work joins.
// Workers only see immutable per-call parameters and their own output range.
#pragma once
#include <algorithm>
#include <condition_variable>
#include <cstddef>
#include <cstdint>
#include <mutex>
#include <thread>
#include <vector>

namespace duohe {
enum Module { sync, distance, geometry, targeting, module_count };
inline std::mutex batch_mutex;
inline uint32_t used[module_count]{};

class SnapshotPool {
    std::mutex mutex;
    std::condition_variable work, done;
    std::vector<std::thread> threads;
    uint64_t epoch = 0;
    uint32_t active = 0, pending = 0;
    bool stopping = false;
    void* context = nullptr;
    void (*execute)(void*, uint32_t) = nullptr;

    void worker(uint32_t index) {
        uint64_t seen = 0;
        std::unique_lock<std::mutex> lock(mutex);
        for (;;) {
            work.wait(lock, [&] { return stopping || seen != epoch; });
            if (stopping) return;
            seen = epoch;
            if (index >= active) continue;
            lock.unlock();
            execute(context, index);
            lock.lock();
            if (--pending == 0) done.notify_one();
        }
    }
public:
    ~SnapshotPool() {
        { std::lock_guard<std::mutex> lock(mutex); stopping = true; }
        work.notify_all();
        for (auto& thread : threads) thread.join();
    }

    template<class Job> void run(uint32_t lanes, Job& job) {
        {
            std::lock_guard<std::mutex> lock(mutex);
            while (threads.size() + 1 < lanes) {
                auto index = static_cast<uint32_t>(threads.size() + 1);
                threads.emplace_back([this, index] { worker(index); });
            }
            context = &job;
            execute = [](void* ptr, uint32_t index) { (*static_cast<Job*>(ptr))(index); };
            active = lanes;
            pending = lanes - 1;
            ++epoch;
        }
        work.notify_all();
        job(0);
        std::unique_lock<std::mutex> lock(mutex);
        done.wait(lock, [&] { return pending == 0; });
    }
};

// No worker destructor may run under the Windows loader lock.
inline SnapshotPool* pool = nullptr;
inline bool owners[module_count]{};

// Caller validates count and lanes and holds batch_mutex. Kernels must not throw.
template<class Range>
void distribute(Module module, size_t count, uint32_t lanes, Range range) {
    lanes = std::min(lanes, static_cast<uint32_t>(count));
    if (lanes == 1) {
        range(0, count);
    } else if (lanes > 1) {
        if (!pool) pool = new SnapshotPool;
        owners[module] = true;
        auto job = [&](uint32_t index) {
            range(count * index / lanes, count * (index + 1) / lanes);
        };
        pool->run(lanes, job);
    }
    used[module] = lanes;
}

inline void release(Module module) {
    used[module] = 0;
    owners[module] = false;
    for (bool owner : owners) if (owner) return;
    delete pool;
    pool = nullptr;
}
}
