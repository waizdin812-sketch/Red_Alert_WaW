// FootClass hashes the integer output of the game's lookup-table square root.
// All arithmetic here is integer arithmetic, independent of the dump host's FPU.
#pragma once
#include <cstdint>

namespace fuckre {
inline unsigned high_bit(uint64_t n) {
    unsigned bit=0;
    while(n>>=1)++bit;
    return bit;
}
// Positive magnitudes only. x87 RC: nearest-even, down, up, truncate.
inline uint64_t round_significand(uint64_t n,unsigned bits,unsigned rounding) {
    if(!n)return 0;
    unsigned length=high_bit(n)+1;
    if(length<=bits)return n;
    unsigned shift=length-bits;
    uint64_t step=uint64_t(1)<<shift,tail=n&(step-1),base=n-tail;
    if(rounding==2 && tail)return base+step;
    if(rounding==0 && (tail>step/2 || (tail==step/2 && (base&step))))return base+step;
    return base;
}
template<class Read>
bool native_foot_length(int32_t x,int32_t y,int32_t z,uint32_t cw,uint32_t convert_cw,
                        Read read,uint32_t& result) {
    unsigned pc=(cw>>8)&3,rc=(cw>>10)&3;
    if(pc==1)return false;
    unsigned precision=pc==0?24:pc==2?53:64;
    auto square=[&](int32_t v){return round_significand(uint64_t(int64_t(v)*v),precision,rc);};
    uint64_t sum=round_significand(square(x)+square(y),precision,rc);
    sum=round_significand(sum+square(z),precision,rc);
    if(!sum){result=0;return true;}
    // 0x4DBB26 spills a double; 0x4CAC6D rounds it to single precision.
    sum=round_significand(round_significand(sum,53,rc),24,rc);
    unsigned exponent=high_bit(sum);
    uint32_t mantissa=uint32_t(exponent>=23?sum>>(exponent-23):sum<<(23-exponent));
    uint32_t index=((mantissa&0x7fffffu)|((exponent&1)<<23))>>10;
    uint32_t entry=0;
    if(!read(0x8650bcu+4*index,entry))return false;
    uint32_t root=entry+((127+exponent/2)<<23);
    int power=int((root>>23)&255)-127;
    if(root>>31 || power<0 || power>32)return false;
    uint64_t fraction=(root&0x7fffffu)|0x800000u;
    if(power>=23)result=uint32_t(fraction<<(power-23));
    else {
        unsigned shift=23-power;
        result=uint32_t(round_significand(fraction,unsigned(power+1),(convert_cw>>10)&3)>>shift);
    }
    return true;
}
}
