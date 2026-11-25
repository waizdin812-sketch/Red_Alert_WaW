#include "HistoryRing.h"
#include <cassert>
#include <cstdio>
using namespace fuckre;
int main() {
    HistoryRing ring(64, 1024 * 1024);
    Bytes original(4096, 0);
    for (unsigned frame = 1; frame <= 100; ++frame) {
        Bytes data = original; data[10] = static_cast<unsigned char>(frame);
        ring.push(frame, data, 0);
        auto decoded = ring.decode();
        assert(decoded.back().second == data);
        assert(decoded.size() <= 64);
        assert(ring.storage_bytes() <= 1024 * 1024);
        for (auto& item : decoded) assert(item.second[10] == item.first);
    }
    assert(ring.frames().size() >= 48);
    assert(ring.frames().front().keyframe);
    // Adjacent frames may change length and all bytes; round-trip must be exact.
    for (unsigned frame = 101; frame < 180; ++frame) {
        Bytes data(frame * 7, static_cast<unsigned char>(frame));
        ring.push(frame, data, frame == 130 ? 3 : 0);
        assert(ring.decode().back().second == data);
    }
    HistoryRing small(64, 1200, 1);
    for (unsigned frame = 1; frame < 20; ++frame) {
        Bytes data(700);
        for (unsigned i=0; i<data.size(); ++i) data[i] = (i * 17 + frame * 31) % 251;
        small.push(frame, data, 0);
        assert(small.storage_bytes() <= 1200);
        assert(small.decode().back().second == data);
    }
    // A simulation restart must not mix histories from different matches.
    small.push(0, Bytes{1,2,3}, 0);
    assert(small.frames().size() == 1);
    assert(small.decode().front().second == Bytes({1,2,3}));
    // Repeated render passes for one logic frame must not duplicate snapshots.
    small.push(0, Bytes{4}, 0);
    assert(small.frames().size() == 1);
    Bytes noisy(10000); for (unsigned i=0;i<noisy.size();++i) noisy[i]=i%251;
    auto encoded = encode(noisy, Bytes{});
    assert(decode(encoded, Bytes{}, noisy.size()) == noisy);
    // The byte target must not silently sacrifice the requested 30-frame floor.
    HistoryRing pressure(64,1200,30);
    for(unsigned frame=1;frame<=100;++frame) {
        Bytes data(700);
        for(unsigned i=0;i<data.size();++i)data[i]=(i*17+frame*31)%251;
        pressure.push(frame,data,0);
        auto history=pressure.decode();
        assert(history.size()>=std::min(frame,30u));
        assert(history.back().second==data);
        for(size_t j=0;j<history.size();++j) {
            if(j)assert(history[j].first==history[j-1].first+1);
            for(unsigned i=0;i<history[j].second.size();++i)
                assert(history[j].second[i]==(i*17+history[j].first*31)%251);
        }
    }
    assert(pressure.frames().size()==30);
    assert(pressure.storage_bytes()>1200);
    std::puts("PASS: frame history, XOR codec, resize, bounded eviction, restart, duplicate frames");
}
