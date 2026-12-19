#pragma once
#include <cstdint>
#include <cstdio>
#include <cstring>
namespace fuckre {
inline bool locomotor_code_matches(uint32_t method,const unsigned char* code) {
    unsigned char expected[]={0x8b,0x44,0x24,0x04,0x8b,0x40,0,0xc2,0x04,0};
    switch(method) {
    case 0x4b4c00:case 0x6a4230:expected[6]=0x54;break;
    case 0x4b4c10:case 0x6a4240:expected[6]=0x58;break;
    case 0x4b4c20:case 0x6a4250:expected[6]=0x48;break;
    case 0x4b6670:case 0x4b6680:case 0x4b6690: {
        const unsigned char constant[]={0x83,0xc8,0xff,0xc2,0x04,0};
        return !std::memcmp(code,constant,sizeof(constant));
    }
    default:return false;
    }
    return !std::memcmp(code,expected,sizeof(expected));
}
// Pinned native getter addresses. No virtual calls: read the same field.
template<class Read> bool locomotor_value(uint32_t method,uint32_t self,Read read,uint32_t& value) {
    uint32_t offset=0;
    switch(method) {
    case 0x4b4c00:case 0x6a4230:offset=0x54;break;
    case 0x4b4c10:case 0x6a4240:offset=0x58;break;
    case 0x4b4c20:case 0x6a4250:offset=0x48;break;
    case 0x4b6670:case 0x4b6680:case 0x4b6690:value=0xffffffff;return true;
    default:return false;
    }
    if(self>0xffffffffu-offset)return false;
    return read(self+offset,value);
}
}
