#include "HistoryRing.h"
#include <cassert>
#include <cstdio>
using namespace fuckre;
static Bytes unpack(const PackedBlock& b) {
    assert(b.bytes.size()==b.size);
    return unpack_block(b.bytes,b.raw,b.lz4,block_hash(b.bytes));
}
static auto decoded(const HistoryRing& ring) {
    std::vector<std::pair<uint32_t,Bytes>> result;
    for(const auto& f:ring.frames()) {
        Bytes raw=unpack(*f.base);
        if(f.delta.raw)apply_delta(unpack(f.delta),raw,f.raw_size);
        result.emplace_back(f.number,std::move(raw));
    }
    return result;
}
int main() {
    // Exercise deferred encoding across line breaks and both padding lengths.
    Bytes sample(6146);
    uint32_t state=1;
    for(auto& byte:sample) {state=1664525u*state+1013904223u;byte=state>>24;}
    for(int i=0;i<3;++i) {
        auto b=PackedBlock::pack(sample);
        FILE* file=std::fopen("test-history-wire.tmp","w+bx");
        assert(file);
        b.write(file);
        std::rewind(file);
        char line[4200];
        unsigned raw,size,lz4,hash;
        assert(std::fgets(line,sizeof(line),file));
        assert(std::sscanf(line," block_raw=%u size=%u lz4=%u hash=%x",&raw,&size,&lz4,&hash)==4);
        Bytes encoded;
        while(std::fgets(line,sizeof(line),file)) {
            assert(!std::strncmp(line,"[Fuck_RE] B64 ",14));
            line[std::strcspn(line,"\r\n")]=0;
            append_base64(line+14,encoded);
        }
        std::fclose(file);
        std::remove("test-history-wire.tmp");
        assert(encoded.size()==size && unpack_block(encoded,raw,lz4,hash)==sample);
        sample.pop_back();
    }
    HistoryRing ring(64, 1024 * 1024);
    Bytes original(4096, 0);
    for (unsigned frame = 1; frame <= 100; ++frame) {
        Bytes data = original; data[10] = static_cast<unsigned char>(frame);
        ring.push(frame, data, 0);
        auto items = decoded(ring);
        assert(items.back().second == data);
        assert(items.size() <= 64);
        assert(ring.storage_bytes() <= 1024 * 1024);
        for (auto& item : items) assert(item.second[10] == item.first);
    }
    assert(ring.frames().size() >= 48);
    assert(ring.frames().front().base);
    // Adjacent frames may change length and all bytes; round-trip must be exact.
    for (unsigned frame = 101; frame < 180; ++frame) {
        Bytes data(frame * 7, static_cast<unsigned char>(frame));
        ring.push(frame, data, frame == 130 ? 3 : 0);
        assert(decoded(ring).back().second == data);
    }
    HistoryRing small(64, 1200, 1);
    for (unsigned frame = 1; frame < 20; ++frame) {
        Bytes data(700);
        for (unsigned i=0; i<data.size(); ++i) data[i] = (i * 17 + frame * 31) % 251;
        small.push(frame, data, 0);
        assert(small.storage_bytes() <= 1200);
        assert(decoded(small).back().second == data);
    }
    // A simulation restart must not mix histories from different matches.
    small.push(0, Bytes{1,2,3}, 0);
    assert(small.frames().size() == 1);
    assert(decoded(small).front().second == Bytes({1,2,3}));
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
        auto history=decoded(pressure);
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
