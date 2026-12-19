#pragma once
#include "NativeFootLength.h"
#include "NativeTechnoChecksum.h"

namespace fuckre {
// Concrete checksum suffixes called by vtable+0x34. Resolve all references
// and table lookups from the same archive as the Object/Radio/Techno prefix.
template<class ResolveId,class ResolveIdentity,class Read>
bool native_concrete_techno(uint32_t type,const Bytes& raw,uint32_t session,uint32_t frame,
                           uint32_t cw,uint32_t convert_cw,ResolveId id,ResolveIdentity identity,
                           Read read,NativeChecksum& running) {
    if(type!=1 && type!=2 && type!=6 && type!=15)return false;
    NativeChecksum sum=running;
    if(!native_techno_checksum(raw,session,frame,id,identity,read,sum))return false;
    auto word=[&](size_t at){return get32(raw,at);};
    auto bytes=[&](size_t at,size_t n){if(at+n>raw.size())throw std::runtime_error("short checksum field");return raw.data()+at;};
    auto flag=[&](size_t at){sum.add_bool(*bytes(at,1));};
    auto ref=[&](size_t at){
        uint32_t address=word(at),uid=0;
        if(!address)return true;
        if(!id(address,uid))return false;
        sum.add_word(uid);return true;
    };
    auto timer=[&](size_t at){
        uint32_t start=word(at),left=word(at+8),elapsed=frame-start;
        if(start!=0xffffffffu)left=int32_t(elapsed)<int32_t(left)?left-elapsed:0;
        sum.add_word(left);
    };
    try {
        if(type==6) { // Building 0x454260
            timer(0x528);timer(0x6d0);
            for(size_t at:{0x534,0x538,0x53c})sum.add_word(word(at));
            if(!ref(0x540))return false;
            sum.add_word(word(0x544));if(!ref(0x548))return false;
            timer(0x550);
            for(size_t at:{0x5fc,0x618,0x61c})sum.add_word(word(at));
            for(size_t at:{0x660,0x6ea,0x6ca,0x6cb,0x6dc,0x6dd,0x6e8,0x6de,0x6df,0x6e0,0x6e1,0x6e2,0x6e3,0x6e4,0x6cc,0x6e5,0x6e6})flag(at);
            sum.add_word(word(0x700)&0xffff);sum.add_byte(*bytes(0x702,1));
        } else {
            // Foot 0x4DBAD0. The first vector is two signed shorts.
            auto length=[&](size_t at,uint32_t& v){
                return native_foot_length(int32_t(word(at)),int32_t(word(at+4)),int32_t(word(at+8)),convert_cw,convert_cw,read,v);
            };
            sum.add_bytes(bytes(0x530,8),8);
            uint32_t xy=word(0x558),v=0;
            if(!native_foot_length(int16_t(xy),int16_t(xy>>16),0,cw,convert_cw,read,v))return false;
            sum.add_short(v);
            if(!length(0x568,v))return false;
            sum.add_word(v);
            sum.add_bytes(bytes(0x578,8),8);sum.add_bytes(bytes(0x580,8),8);
            for(size_t at:{0x5a4,0x5a8,0x5d4,0x5d8})if(!ref(at))return false;
            timer(0x640);sum.add_word(word(0x64c));timer(0x650);
            if(!length(0x678,v))return false;
            sum.add_word(v);
            sum.add_byte(*bytes(0x684,1));sum.add_byte(*bytes(0x685,1));
            for(size_t at:{0x688,0x689,0x68a,0x68b,0x68c,0x68d,0x6af,0x6b0,0x6b1,0x6b2,0x6b3})flag(at);
            sum.add_byte(*bytes(0x6b4,1));
            if(type==1) { // Unit 0x744640
                uint32_t uid=0,rtti=0;
                if(!identity(word(0x6c4),uid,rtti))return false;
                sum.add_word(rtti);sum.add_word(uid);
                if(!ref(0x6c8))return false;
                sum.add_word(word(0x6cc));
                for(size_t at:{0x6d0,0x6d1,0x6d2,0x687})flag(at);
            } else if(type==15) { // Infantry 0x521C90
                sum.add_word(word(0x6c4));timer(0x6c8);sum.add_word(word(0x6d4));
                for(size_t at:{0x6d9,0x6da,0x6db,0x6dc,0x6dd})flag(at);
            } else { // Aircraft 0x41B610
                for(size_t at:{0x6c9,0x6d0,0x6d1})flag(at);
                sum.add_word(uint32_t(int8_t(*bytes(0x6d3,1))));
            }
        }
    } catch(const std::runtime_error&) {return false;}
    running=sum;return true;
}
}
