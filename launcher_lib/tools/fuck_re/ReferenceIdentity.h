#pragma once
#include <cstdint>
#include <cstring>
namespace fuckre {
struct ReferenceIdentity {uint32_t valid=0,uid=0,rtti=0;};
// Read native getter results without invoking game code. Verify actual method
// bytes, including secondary-interface Fetch_ID, instead of trusting a vtable.
template<class Read>
ReferenceIdentity capture_reference_identity(uint32_t address,Read read) {
    ReferenceIdentity out;
    if(!address || address>0xffffffffu-0x14)return out;
    auto word=[&](uint32_t a,uint32_t& v){return read(a,&v,4);};
    uint32_t vt=0,method=0;unsigned char code[10]={};
    const unsigned char fetch[]={0x8b,0x44,0x24,0x04,0x8b,0x40,0x0c,0xc2,0x04,0};
    if(word(address+4,vt)&&vt&&vt<=0xffffffffu-0x14&&word(vt+0x10,method)
        &&method<=0xffffffffu-10&&read(method,code,10)&&std::memcmp(code,fetch,10)==0
        &&word(address+0x10,out.uid))out.valid|=1;
    if(word(address,vt)&&vt&&vt<=0xffffffffu-0x30&&word(vt+0x2c,method)
        &&method<=0xffffffffu-6&&read(method,code,6)&&code[0]==0xb8&&code[5]==0xc3) {
        std::memcpy(&out.rtti,code+1,4);out.valid|=2;
    }
    return out;
}
}
