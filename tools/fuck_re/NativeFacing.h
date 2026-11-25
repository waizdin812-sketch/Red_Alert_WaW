#pragma once
#include "HistoryRing.h"
namespace fuckre {
inline int64_t facing_signed32(uint32_t v) {
    return v<0x80000000u?int64_t(v):int64_t(v)-0x100000000ll;
}
inline int32_t facing_signed16(uint32_t v) {
    v&=65535;return v<32768?int32_t(v):int32_t(v)-65536;
}
// Pure archived-state equivalent of 0x4C93D0. Explicit modular operations
// preserve x86 overflow and short-angle semantics without C++ signed overflow.
inline uint32_t native_facing(const Bytes& bytes,size_t at,uint32_t frame) {
    auto target=get32(bytes,at),initial=get32(bytes,at),start=get32(bytes,at);
    get32(bytes,at);
    auto duration=get32(bytes,at),speed_word=get32(bytes,at);
    auto speed=facing_signed16(speed_word);
    if(speed<=0)return target;
    int64_t remaining=facing_signed32(duration);
    if(start!=0xffffffffu) {
        auto elapsed=facing_signed32(frame-start);
        if(elapsed>=remaining)return target;
        remaining=facing_signed32(duration-uint32_t(elapsed));
    }
    if(!remaining)return target;
    int32_t delta=facing_signed16(target-initial);
    int32_t steps=facing_signed16(uint32_t((delta<0?-delta:delta)/speed));
    if(steps<=0)return target;
    uint32_t correction=uint32_t(int64_t(delta/steps)*remaining);
    return (target&0xffff0000u)|((target-correction)&0xffffu);
}
inline unsigned facing256(uint32_t raw) {return (((raw>>7)+1)>>1)&255;}
inline const char* facing_name(uint32_t raw) {
    static const char* names[]={"North","NorthEast","East","SouthEast","South","SouthWest","West","NorthWest"};
    return names[(((raw&65535)+4096)>>13)&7];
}
}
