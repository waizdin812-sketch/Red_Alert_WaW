#pragma once
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <deque>
#include <memory>
#include "PackedBlock.h"
#include <stdexcept>
#include <utility>
#include <vector>
#if defined(__SSE2__) || (defined(_M_IX86_FP) && _M_IX86_FP >= 2)
#include <emmintrin.h>
#endif
namespace fuckre {
inline void put32(Bytes& out, uint32_t value) {
    for (unsigned i=0; i<4; ++i) out.push_back(static_cast<unsigned char>(value >> (8*i)));
}
inline uint32_t get32(const Bytes& in, size_t& at) {
    if (at>in.size() || in.size()-at<4) throw std::runtime_error("short history block");
    uint32_t v=0; for(unsigned i=0;i<4;++i) v |= uint32_t(in[at++]) << (8*i);
    return v;
}
// Lossless XOR runs. No coordinates, fields or intermediate frames are dropped.
inline Bytes encode(const Bytes& current, const Bytes& previous) {
    Bytes out; size_t i=0;
    auto delta=[&](size_t n) { return current[n] ^ (n<previous.size()?previous[n]:0); };
    const size_t shared=std::min(current.size(),previous.size());
    while(i<current.size()) {
        size_t start=i; bool zero=delta(i)==0;
        // Identical object bodies and padding dominate adjacent game frames.
        // Scan long equal runs a machine word at a time.
        if(zero) {
#if defined(__SSE2__) || (defined(_M_IX86_FP) && _M_IX86_FP >= 2)
            const auto zeroes=_mm_setzero_si128();
            while(i+64<=shared && i-start<=0x7fffffbf) {
                auto difference=zeroes;
                for(unsigned j=0;j<64;j+=16) {
                    auto a=_mm_loadu_si128(reinterpret_cast<const __m128i*>(current.data()+i+j));
                    auto b=_mm_loadu_si128(reinterpret_cast<const __m128i*>(previous.data()+i+j));
                    difference=_mm_or_si128(difference,_mm_xor_si128(a,b));
                }
                if(_mm_movemask_epi8(_mm_cmpeq_epi8(difference,zeroes))!=0xffff)break;
                i+=64;
            }
#endif
            while(i+8<=shared && i-start<=0x7ffffff7 && !std::memcmp(current.data()+i,previous.data()+i,8))i+=8;
            const uint64_t zeros=0;
            while(i>=shared && i+8<=current.size() && i-start<=0x7ffffff7 && !std::memcmp(current.data()+i,&zeros,8))i+=8;
        }
        while(i<current.size() && (delta(i)==0)==zero && i-start<0x7fffffff) ++i;
        put32(out, uint32_t(i-start) | (zero?0x80000000u:0));
        if(!zero) for(size_t n=start;n<i;++n) out.push_back(static_cast<unsigned char>(delta(n)));
    }
    return out;
}
// Deltas leave identical runs in place. Advancing the oldest retained image
// only touches changed bytes, including when budget pressure evicts every frame.
inline void apply_delta(const Bytes& packed, Bytes& image, size_t size) {
    image.resize(size);
    size_t at=0,dest=0;
    while(at<packed.size()) {
        uint32_t tag=get32(packed,at);
        size_t count=tag&0x7fffffff;
        if(!count || count>size-dest)
            throw std::runtime_error("invalid history run");
        if(!(tag&0x80000000u)) {
            if(count>packed.size()-at)throw std::runtime_error("short history literal");
            for(size_t i=0;i<count;++i)image[dest+i]^=packed[at+i];
            at+=count;
        }
        dest+=count;
    }
    if(dest!=size)throw std::runtime_error("incomplete history");
}
inline Bytes decode(const Bytes& packed,const Bytes& previous,size_t size) {
    Bytes image=previous;
    apply_delta(packed,image,size);
    return image;
}
// A compressed base is shared by all retained frames that refer to it.
// Each delta is relative to that base, so evicting a frame never rebases or
// recompresses its successors. Only the current base has an uncompressed
// working copy for fast simulation-thread comparisons.
struct Frame {
    uint32_t number, issues;
    size_t raw_size;
    std::shared_ptr<const PackedBlock> base;
    PackedBlock delta;
    uint32_t capture_us=0, read_us=0;
};
class HistoryRing {
    size_t limit_, budget_, minimum_, bytes_=0;
    uint64_t evicted_=0, rejected_=0;
    std::deque<Frame> frames_;
    Bytes base_image_;
public:
    HistoryRing(size_t frames=64,size_t budget=64*1024*1024,size_t minimum=30)
        :limit_(frames),budget_(budget),minimum_(minimum) {
        if(!minimum || minimum>frames)throw std::invalid_argument("invalid frame retention");
    }
    const std::deque<Frame>& frames() const {return frames_;}
    size_t storage_bytes() const {return bytes_;}
    uint64_t evicted() const {return evicted_;}
    uint64_t rejected() const {return rejected_;}
    void set_capture_time(uint32_t number,uint32_t micros,uint32_t read_micros) {
        if(!frames_.empty() && frames_.back().number==number) {
            frames_.back().capture_us=micros;
            frames_.back().read_us=read_micros;
        }
    }
    void clear() {frames_.clear();base_image_.clear();bytes_=0;}
    Frame snapshot(uint32_t number,const Bytes& raw,uint32_t issues) const {
        Frame f{number,issues,raw.size(),nullptr,{}};
        if(!frames_.empty() && number>=frames_.back().number && !raw.empty()) {
            f.base=frames_.back().base;
            auto runs=encode(raw,base_image_);
            f.delta=PackedBlock::pack(runs);
            // When object array growth shifts most byte offsets, a fresh base
            // avoids carrying an expensive delta on every subsequent tick.
            if(f.delta.size<=std::max(256u,f.base->size/4))return f;
        }
        f.base=std::make_shared<PackedBlock>(PackedBlock::pack(raw));
        f.delta=PackedBlock{};
        return f;
    }
    Bytes push(uint32_t number,Bytes raw,uint32_t issues) {
        if(!frames_.empty() && number==frames_.back().number)return raw;
        Frame f=snapshot(number,raw,issues);
        if(!frames_.empty() && number<frames_.back().number)clear();
        bool new_base=frames_.empty() || frames_.back().base!=f.base;
        frames_.push_back(std::move(f));
        const auto& newest=frames_.back();
        bytes_+=newest.delta.text.size();
        if(new_base) {
            bytes_+=newest.base->text.size();
            base_image_.swap(raw);
        }
        while(frames_.size()>limit_ || (bytes_>budget_ && frames_.size()>minimum_)) {
            const auto& head=frames_.front();
            bytes_-=head.delta.text.size();
            if(head.base!=frames_[1].base)bytes_-=head.base->text.size();
            frames_.pop_front();
            ++evicted_;
        }
        return raw;
    }
};
}
