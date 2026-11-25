#pragma once
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <deque>
#include <stdexcept>
#include <utility>
#include <vector>
namespace fuckre {
using Bytes = std::vector<unsigned char>;
inline void put32(Bytes& out, uint32_t value) {
    for (unsigned i=0; i<4; ++i) out.push_back(static_cast<unsigned char>(value >> (8*i)));
}
inline uint32_t get32(const Bytes& in, size_t& at) {
    if (at+4>in.size()) throw std::runtime_error("short history block");
    uint32_t v=0; for(unsigned i=0;i<4;++i) v |= uint32_t(in[at++]) << (8*i);
    return v;
}
// Lossless XOR runs. No coordinates, fields or intermediate frames are dropped.
inline Bytes encode(const Bytes& current, const Bytes& previous) {
    Bytes out; size_t i=0;
    auto delta=[&](size_t n) { return current[n] ^ (n<previous.size()?previous[n]:0); };
    while(i<current.size()) {
        size_t start=i; bool zero=delta(i)==0;
        while(i<current.size() && (delta(i)==0)==zero && i-start<0x7fffffff) ++i;
        put32(out, uint32_t(i-start) | (zero?0x80000000u:0));
        if(!zero) for(size_t n=start;n<i;++n) out.push_back(static_cast<unsigned char>(delta(n)));
    }
    return out;
}
inline Bytes decode(const Bytes& packed, const Bytes& previous, size_t size) {
    Bytes out(size); size_t at=0, dest=0;
    while(at<packed.size()) {
        uint32_t tag=get32(packed,at); size_t count=tag&0x7fffffff;
        if(!count || count>size-dest || (!(tag&0x80000000u) && count>packed.size()-at))
            throw std::runtime_error("invalid history run");
        for(size_t n=0;n<count;++n,++dest)
            out[dest]=(dest<previous.size()?previous[dest]:0)^((tag&0x80000000u)?0:packed[at++]);
    }
    if(dest!=size) throw std::runtime_error("incomplete history");
    return out;
}
struct Frame { uint32_t number, issues; bool keyframe; size_t raw_size; Bytes packed; };
class HistoryRing {
    size_t limit_, budget_, minimum_, bytes_=0; unsigned serial_=0; uint64_t evicted_=0, rejected_=0;
    std::deque<Frame> frames_; Bytes previous_;
public:
    HistoryRing(size_t frames=64, size_t budget=64*1024*1024, size_t minimum=30)
        :limit_(frames),budget_(budget),minimum_(minimum) {
        if(!minimum || minimum>frames)throw std::invalid_argument("invalid frame retention");
    }
    const std::deque<Frame>& frames() const {return frames_;}
    size_t storage_bytes() const {return bytes_;}
    uint64_t evicted() const {return evicted_;}
    uint64_t rejected() const {return rejected_;}
    void clear() {frames_.clear(); previous_.clear(); bytes_=0; serial_=0;}
    void push(uint32_t number, const Bytes& raw, uint32_t issues) {
        if(!frames_.empty() && number==frames_.back().number) return;
        if(!frames_.empty() && number<frames_.back().number) clear();
        bool key=frames_.empty() || serial_%16==0;
        Bytes packed=encode(raw,key?Bytes{}:previous_);
        // The byte budget is a soft target: retaining the minimum complete
        // frames has precedence. Never erase history because one frame is large.
        frames_.push_back({number,issues,key,raw.size(),std::move(packed)});
        bytes_+=frames_.back().packed.size(); previous_=raw; ++serial_;
        while(frames_.size()>limit_ || (bytes_>budget_ && frames_.size()>minimum_)) {
            size_t next_key=1;
            while(next_key<frames_.size() && !frames_[next_key].keyframe)++next_key;
            if(next_key<frames_.size() && frames_.size()-next_key>=minimum_) {
                for(size_t i=0;i<next_key;++i) {
                    bytes_-=frames_.front().packed.size();frames_.pop_front();++evicted_;
                }
                continue;
            }
            // Promote the next delta to a keyframe before removing its base.
            // This avoids discarding a whole segment and dropping below 30.
            if(frames_.size()>1 && !frames_[1].keyframe) {
                auto first=fuckre::decode(frames_[0].packed,Bytes{},frames_[0].raw_size);
                auto next=fuckre::decode(frames_[1].packed,first,frames_[1].raw_size);
                auto full=encode(next,Bytes{});
                bytes_-=frames_[1].packed.size();bytes_+=full.size();
                frames_[1].packed=std::move(full);frames_[1].keyframe=true;
            }
            bytes_-=frames_.front().packed.size();frames_.pop_front();++evicted_;
        }
    }
    std::vector<std::pair<uint32_t,Bytes>> decode() const {
        std::vector<std::pair<uint32_t,Bytes>> result; Bytes prior;
        for(const auto& f:frames_) {prior=fuckre::decode(f.packed,f.keyframe?Bytes{}:prior,f.raw_size);result.emplace_back(f.number,prior);}
        return result;
    }
};
}
