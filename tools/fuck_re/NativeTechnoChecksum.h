#pragma once
#include "NativeRadioChecksum.h"
namespace fuckre {
// TechnoClass 0x70C270, including Radio/Mission/Object bases. Still not the
// complete CRC of a concrete Unit/Infantry/Building/Aircraft instance.
template<class ResolveId,class ResolveIdentity,class ReadWord>
bool native_techno_checksum(const Bytes& raw,uint32_t session,uint32_t frame,
                            ResolveId id,ResolveIdentity identity,ReadWord read,
                            NativeChecksum& running) {
    NativeChecksum sum=running;
    if(!native_radio_checksum(raw,session,frame,id,identity,read,sum))return false;
    try {
        auto word=[&](size_t at){return get32(raw,at);};
        auto byte=[&](size_t at){
            if(at>=raw.size())throw std::runtime_error("missing Techno CRC byte");
            return raw[at];
        };
        auto timer=[&](size_t at) {
            uint32_t start=word(at),left=word(at+8),elapsed=frame-start;
            if(start!=0xffffffffu)left=(elapsed^0x80000000u)<(left^0x80000000u)?left-elapsed:0;
            sum.add_word(left);
        };
        sum.add_word(word(0x214));
        if(raw.size()<0x168)return false;
        sum.add_bytes(raw.data()+0x158,8);sum.add_bytes(raw.data()+0x160,8);
        timer(0x168);
        sum.add_word(word(0x210));sum.add_word(word(0x220));timer(0x240);
        // Native float overload hashes the four original bytes without conversion.
        sum.add_word(word(0x24c));sum.add_bool(byte(0x250));
        sum.add_word(word(0x260));sum.add_word(word(0x2e8));timer(0x2ec);
        sum.add_word(word(0x2fc));timer(0x1fc);sum.add_word(word(0x300));
        for(size_t at:{0x328,0x32c,0x330,0x334})sum.add_word(word(at));
        for(size_t at:{0x3cd,0x3cf,0x3d0,0x3d1,0x3d2,0x3d3,0x3d4,0x3d5,0x418,0x419})sum.add_bool(byte(at));
        if(session==0||session==5)for(size_t at:{0x41a,0x41b,0x41c})sum.add_bool(byte(at));
        sum.add_bool(byte(0x41d));sum.add_word(word(0x504));
        sum.add_word(byte(0x41e));sum.add_word(byte(0x41f));sum.add_byte(byte(0x420));
        for(auto pair:{std::pair<size_t,size_t>{0x45c,0x468},{0x474,0x480}}) {
            uint32_t count=word(pair.second);sum.add_word(count);
            if(!count||count>=0x80000000u)continue;
            if(count>100000)return false;
            uint32_t array=word(pair.first),amounts=pair.first==0x45c?word(0x444):0;
            if(!array||array>0xffffffffu-count*4)return false;
            if(pair.first==0x45c&&(!amounts||amounts>0xffffffffu-count*4))return false;
            for(uint32_t i=0;i<count;++i) {
                uint32_t address=0,uid=0,value=0;
                if(!read(array+i*4,address)||!address||!id(address,uid))return false;
                sum.add_word(uid);
                if(pair.first==0x45c) {
                    if(!read(amounts+i*4,value))return false;
                    sum.add_word(value);
                }
            }
        }
    } catch(const std::runtime_error&) {return false;}
    running=sum;return true;
}
}
