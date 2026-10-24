// WAW CPU counts v4. Windows baseline ISA, static CRT, no engine dependencies.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <tlhelp32.h>
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <limits>
#include <queue>
#include <vector>

namespace {
constexpr uint32_t Version = 4;
constexpr size_t Kinds = 3;
constexpr size_t Rounds = 3;
thread_local volatile uint64_t Sink = 0;

uint32_t random_next(uint32_t& state) {
    state ^= state << 13; state ^= state >> 17; state ^= state << 5;
    return state;
}

struct Unit {
    double x, y, vx, vy, health;
    uint32_t team, flags;
};

struct alignas(64) MemoryNode {
    uint32_t next, value;
    uint32_t padding[14];
};
static_assert(sizeof(MemoryNode) == 64, "memory workload requires cache-line nodes");

struct PathNode { int cost, cell; };
struct PathCompare {
    bool operator()(const PathNode& a, const PathNode& b) const {
        return a.cost != b.cost ? a.cost > b.cost : a.cell > b.cell;
    }
};

class Workloads {
    static constexpr int Side = 200;
    static constexpr int CorridorPositions = (Side - 1) / 12 + 1;
    static constexpr size_t UnitCount = 640;
    std::vector<Unit> units;
    std::array<std::vector<MemoryNode>, 3> memory;
    std::array<uint32_t, 3> cursors{};
    std::array<unsigned char, Side * Side> blocked{};
    std::array<int, Side * Side> distance{};
    std::vector<PathNode> heap;
public:
    Workloads() : units(UnitCount) {
        uint32_t rng = 0x4172B19Du;
        for (auto& u : units) {
            u.x = random_next(rng) % 2048;
            u.y = random_next(rng) % 2048;
            u.vx = (static_cast<int>(random_next(rng) % 33) - 16) / 16.0;
            u.vy = (static_cast<int>(random_next(rng) % 33) - 16) / 16.0;
            u.health = 1 + random_next(rng) % 1000;
            u.team = random_next(rng) % 8;
            u.flags = random_next(rng) % 4;
        }
        constexpr size_t Sizes[] = {256 * 1024, 2 * 1024 * 1024, 16 * 1024 * 1024};
        for (size_t k = 0; k < memory.size(); ++k) {
            auto& nodes = memory[k];
            nodes.resize(Sizes[k] / sizeof(MemoryNode));
            std::vector<uint32_t> order(nodes.size());
            for (uint32_t i = 0; i < order.size(); ++i) order[i] = i;
            for (size_t i = order.size() - 1; i > 0; --i)
                std::swap(order[i], order[random_next(rng) % (i + 1)]);
            for (size_t i = 0; i < order.size(); ++i) {
                nodes[order[i]].next = order[(i + 1) % order.size()];
                nodes[order[i]].value = random_next(rng);
            }
        }
        for (int y = 0; y < Side; ++y)
            for (int x = 0; x < Side; ++x)
                blocked[y * Side + x] = (random_next(rng) % 100 < 24
                    && x % 12 != 0 && y % 12 != 0);
        heap.reserve(Side * Side * 2);
    }

    uint64_t update_units() {
        uint64_t checksum = 0;
        std::array<double, UnitCount> health{};
        for (size_t i = 0; i < units.size(); ++i) health[i] = units[i].health;
        for (size_t i = 0; i < units.size(); ++i) {
            const auto& u = units[i];
            double best = 256.0 * 256.0;
            size_t selected = units.size();
            // Dense battle stress: hundreds of actors acquire targets. This
            // intentionally stresses search; it does not clone RA2's algorithm.
            for (size_t index = 0; index < units.size(); ++index) {
                const auto& target = units[index];
                if (target.team == u.team || target.flags == 3 || health[index] < 10) continue;
                // Scalar arithmetic, irregular reads and data-dependent branches.
                const double dx = target.x + target.vx * 0.5 - u.x;
                const double dy = target.y + target.vy * 0.5 - u.y;
                const double d2 = dx * dx + dy * dy;
                if (d2 < best) { best = d2; selected = index; }
            }
            checksum += (selected + 1) * (i + 1);
            if (selected < units.size() && u.flags != 2) {
                // Attack/armor and short projectile integration, scalar doubles.
                const auto& target = units[selected];
                const double damage = (24.0 + u.team * 3.0) * (1.0 - target.flags * 0.125);
                double x = u.x, y = u.y;
                const double length = std::sqrt(std::max(best, 1.0));
                const double vx = (target.x - x) / length * 8.0;
                const double vy = (target.y - y) / length * 8.0;
                for (int step = 0; step < 16; ++step) {
                    x += vx; y += vy;
                    const double dx = target.x - x, dy = target.y - y;
                    if (dx * dx + dy * dy < 100.0) {
                        health[selected] = std::max(0.0, health[selected] - damage);
                        checksum += static_cast<uint64_t>(health[selected]) + step;
                        break;
                    }
                }
            }
        }
        return checksum;
    }

    int find_path(int start, int goal) {
        distance.fill(std::numeric_limits<int>::max());
        heap.clear();
        auto heuristic = [goal](int cell) {
            return std::abs(cell % Side - goal % Side) + std::abs(cell / Side - goal / Side);
        };
        distance[start] = 0;
        heap.push_back({heuristic(start), start});
        while (!heap.empty()) {
            std::pop_heap(heap.begin(), heap.end(), PathCompare{});
            const auto current = heap.back(); heap.pop_back();
            const int cell = current.cell;
            if (current.cost != distance[cell] + heuristic(cell)) continue;
            if (cell == goal) return distance[cell];
            const int x = cell % Side, y = cell / Side;
            const int neighbours[] = {x > 0 ? cell - 1 : -1,
                x + 1 < Side ? cell + 1 : -1, y > 0 ? cell - Side : -1,
                y + 1 < Side ? cell + Side : -1};
            for (const int next : neighbours) {
                if (next < 0 || (blocked[next] && next != goal)) continue;
                const int cost = distance[cell] + 1;
                if (cost >= distance[next]) continue;
                distance[next] = cost;
                heap.push_back({cost + heuristic(next), next});
                std::push_heap(heap.begin(), heap.end(), PathCompare{});
            }
        }
        return Side * Side;
    }

    uint64_t pathfinding() {
        uint64_t checksum = 0;
        // A whole wave of 256 path requests through obstacles and clear corridors.
        // Independent routes stress path search, not a multi-agent solver.
        for (int i = 0; i < 256; ++i) {
            const int start = (i % CorridorPositions) * 12 * Side
                + ((i / CorridorPositions) % CorridorPositions) * 12;
            const int goal = ((i * 7 + i / 17 + 5) % CorridorPositions) * 12 * Side
                + ((i * 11 + i / 13 + 4) % CorridorPositions) * 12;
            checksum = checksum * 257 + find_path(start, goal);
        }
        return checksum;
    }

    uint64_t object_access() {
        uint64_t checksum = 0;
        for (size_t k = 0; k < memory.size(); ++k) {
            const auto& nodes = memory[k];
            uint32_t index = cursors[k], state = 0x9E3779B9u;
            for (int i = 0; i < 8192; ++i) {
                const auto& n = nodes[index];
                state = (state ^ n.value) * 1664525u + 1013904223u;
                if (state & 1) state ^= state >> 7;
                index = n.next; // Dependent loads prevent SIMD/parallel stream substitution.
            }
            cursors[k] = index;
            checksum = checksum * 65599 + state + index;
        }
        return checksum;
    }

    __declspec(noinline) uint64_t batch(size_t kind) {
        switch (kind) {
        case 0: return update_units();
        case 1: return pathfinding();
        default: return object_access();
        }
    }
};

double now_seconds() {
    static const double frequency = [] {
        LARGE_INTEGER value; QueryPerformanceFrequency(&value);
        return static_cast<double>(value.QuadPart);
    }();
    LARGE_INTEGER value; QueryPerformanceCounter(&value);
    return value.QuadPart / frequency;
}

void warm_up(Workloads& work, size_t kind, double seconds, uint64_t& checksum) {
    const double start = now_seconds();
    double elapsed;
    do {
        checksum = checksum * 33 + work.batch(kind);
        elapsed = now_seconds() - start;
    } while (elapsed < seconds);
    Sink = checksum;
}

class ThreadAffinity {
    HANDLE thread = GetCurrentThread();
    GROUP_AFFINITY previous{};
    bool bound = false;
public:
    ThreadAffinity() {
        GROUP_AFFINITY current{};
        DWORD_PTR process_mask = 0, system_mask = 0;
        if (!GetThreadGroupAffinity(thread, &current)
                || !GetProcessAffinityMask(GetCurrentProcess(), &process_mask, &system_mask)) return;
        // Group-affinity APIs can otherwise override a caller's explicit
        // process restriction on recent Windows. Respect CPU0 exclusion.
        if (current.Group == 0 && process_mask && !(process_mask & 1)) return;
        GROUP_AFFINITY cpu0{}; cpu0.Mask = 1; cpu0.Group = 0;
        bound = SetThreadGroupAffinity(thread, &cpu0, &previous) != FALSE;
    }
    bool valid() const { return bound; }
    bool restore() {
        if (!bound) return true;
        if (!SetThreadGroupAffinity(thread, &previous, nullptr)) return false;
        bound = false;
        return true;
    }
    ~ThreadAffinity() { restore(); }
};

bool on_cpu0() {
    PROCESSOR_NUMBER cpu{};
    GetCurrentProcessorNumberEx(&cpu);
    return cpu.Group == 0 && cpu.Number == 0;
}

int game_status() {
    // Do not contend with an actual match for its only permitted processor.
    const HANDLE snapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (snapshot == INVALID_HANDLE_VALUE) return 6;
    PROCESSENTRY32W entry{}; entry.dwSize = sizeof(entry);
    int status = 0;
    if (!Process32FirstW(snapshot, &entry)) {
        CloseHandle(snapshot);
        return 6;
    }
    do {
        if (_wcsicmp(entry.szExeFile, L"gamemd.exe") == 0
                || _wcsicmp(entry.szExeFile, L"game.exe") == 0
                || _wcsicmp(entry.szExeFile, L"YURI.exe") == 0
                || _wcsicmp(entry.szExeFile, L"ra2.exe") == 0
                || _wcsicmp(entry.szExeFile, L"ra2md.exe") == 0) {
            status = 5; break;
        }
    } while (Process32NextW(snapshot, &entry));
    CloseHandle(snapshot);
    return status;
}
}

extern "C" __declspec(dllexport) uint32_t waw_cpu_benchmark_version() { return Version; }

extern "C" __declspec(dllexport) uint64_t waw_cpu_benchmark_selftest() {
    try {
        Workloads work;
        return (work.batch(0) * 65599 + work.batch(1)) * 65599 + work.batch(2);
    } catch (...) { return 0; }
}

// Raw-count ABI. The DLL neither normalizes throughput nor generates a score.
struct WawCpuCounts {
    uint32_t version, rounds;
    uint64_t counts[Kinds * Rounds]; // kind-major, three rounds per task
    double elapsed[Kinds * Rounds];
    uint64_t checksum;
    uint32_t processor, reserved;
};
static_assert(sizeof(WawCpuCounts) == 168, "unexpected raw count ABI layout");

extern "C" __declspec(dllexport) int waw_cpu_benchmark_counts(
        uint32_t result_size, double seconds, WawCpuCounts* result) {
    if (!result || result_size != sizeof(WawCpuCounts) || !std::isfinite(seconds)
            || seconds < 0.01 || seconds > 2.0) return 1;
    *result = {};
    ThreadAffinity affinity;
    if (!affinity.valid()) return 2;
    try {
        if (const int status = game_status()) return status;
        Workloads work;
        uint64_t checksum = 0;
        // Same warm-up as the existing workloads; no warm-up counts included.
        for (size_t kind = 0; kind < Kinds; ++kind) warm_up(work, kind, 0.06, checksum);
        for (size_t round = 0; round < Rounds; ++round) {
            for (size_t kind = 0; kind < Kinds; ++kind) {
                if (!on_cpu0()) return 2;
                if (const int status = game_status()) return status;
                const size_t index = kind * Rounds + round;
                const double start = now_seconds();
                double elapsed;
                do {
                    checksum = checksum * 33 + work.batch(kind);
                    elapsed = now_seconds() - start;
                    // Only complete batches finished by the deadline count.
                    // A last batch crossing the deadline is discarded, not
                    // counted as extra work within the nominal time window.
                    if (elapsed <= seconds) ++result->counts[index];
                } while (elapsed < seconds);
                result->elapsed[index] = elapsed;
            }
        }
        Sink = checksum;
        result->version = 1;
        result->rounds = Rounds;
        result->checksum = checksum;
        result->processor = 0;
        if (!affinity.restore()) { *result = {}; return 4; }
        return 0;
    } catch (...) { *result = {}; return 3; }
}
