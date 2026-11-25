#pragma once
#include "NativeBaseChecksum.h"
namespace fuckre {
// RadioClass 0x65AB10. This is still a shared prefix, not a Techno CRC.
// All callbacks resolve archived data; no native virtual call is made.
template<class ResolveId,class ResolveIdentity,class ReadWord>
bool native_radio_checksum(const Bytes& raw,uint32_t session,uint32_t frame,
                           ResolveId id,ResolveIdentity identity,ReadWord read,
                           NativeChecksum& running) {
    NativeChecksum sum=running;
    if(!native_base_checksum(raw,session,frame,true,id,sum))return false;
    try {
        size_t at=0xe8;uint32_t count=get32(raw,at);
        sum.add_word(count);
        // Native signed count <= 0 skips traversal but still contributes count.
        if(count && count<0x80000000u) {
            if(count>100000)return false;
            at=0xe4;uint32_t array=get32(raw,at);
            if(!array||array>0xffffffffu-count*4)return false;
            for(uint32_t i=0;i<count;++i) {
                uint32_t address=0,uid=0,rtti=0;
                if(!read(array+i*4,address))return false;
                if(!address)continue;
                if(!identity(address,uid,rtti))return false;
                sum.add_word(uid);sum.add_word(rtti);
            }
        }
    } catch(const std::runtime_error&) {return false;}
    running=sum;return true;
}
}
