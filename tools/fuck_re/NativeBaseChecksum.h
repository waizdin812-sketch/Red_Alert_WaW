#pragma once
#include "HistoryRing.h"
#include "NativeChecksum.h"
namespace fuckre {
// Shared Object/Mission prefix only: never publish this as a derived object's
// complete CRC. Resolve supplies audited Fetch_ID results from archived data.
template<class Resolve>
bool native_base_checksum(const Bytes& raw,uint32_t session,uint32_t frame,
                          bool mission,Resolve resolve,NativeChecksum& running) {
    NativeChecksum sum=running;
    try {
        auto word=[&](size_t at){return get32(raw,at);};
        auto byte=[&](size_t at){
            if(at>=raw.size())throw std::runtime_error("missing base CRC byte");
            return raw[at];
        };
        sum.add_word(word(0x10));sum.add_bool(byte(0x20));
        // NPSE island 0xC4C3F3, entered by ObjectClass 0x5F6250.
        if(word(0)==0x7e46e4 && byte(0x23)==0xd7) {
            sum.add_word(word(0x18));
            sum.add_word(uint32_t(byte(0x21))|(uint32_t(byte(0x22))<<8));
        }
        for(size_t at:{0x30,0x34}) {
            uint32_t address=word(at),uid=0;
            if(address) {
                if(!resolve(address,uid))return false;
                sum.add_word(uid);
            }
        }
        sum.add_word(word(0x6c));sum.add_bool(byte(0x74));
        if(session==0||session==5) {
            sum.add_bool(byte(0x80));sum.add_bool(byte(0x83));
        }
        for(size_t at:{0x81,0x84,0x8c,0x8d,0x8f,0x90})sum.add_bool(byte(at));
        for(size_t at:{0x9c,0xa0,0xa4})sum.add_word(word(at));
        if(mission) {
            // MissionClass 0x5B3970, including native signed timer comparison.
            for(size_t at:{0xac,0xb0,0xb4,0xbc})sum.add_word(word(at));
            uint32_t start=word(0xc8),left=word(0xd0);
            if(start!=0xffffffffu) {
                uint32_t elapsed=frame-start;
                // Flip sign bits to compare as signed without implementation-
                // defined uint32 -> int32 conversions or signed overflow.
                left=(elapsed^0x80000000u)<(left^0x80000000u)?left-elapsed:0;
            }
            sum.add_word(left);sum.add_word(word(0xc0));
        }
    } catch(const std::runtime_error&) {return false;}
    running=sum;return true;
}
}
