#pragma once
#include "HistoryRing.h"
#include "NativeChecksum.h"
namespace fuckre {
// Complete field sequences for the listed native routines. Unsupported RTTI
// returns false; a base-class-only checksum must never be labeled a full CRC.
inline bool native_object_checksum(uint32_t rtti,const Bytes& raw,NativeChecksum& running) {
    if(rtti!=28 && rtti!=27 && rtti!=33 && rtti!=30 && rtti!=55 && rtti!=54
        && rtti!=26 && rtti!=9 && rtti!=5)return false;
    NativeChecksum sum=running;
    try {
        auto word=[&](size_t offset){return get32(raw,offset);};
        auto byte=[&](size_t offset){
            if(offset>=raw.size())throw std::runtime_error("missing CRC byte");
            return raw[offset];
        };
        auto string=[&](size_t offset) {
            std::string value;
            while(offset<raw.size() && raw[offset])value+=char(raw[offset++]);
            if(offset==raw.size())throw std::runtime_error("unterminated CRC string");
            sum.add_string(value);
        };
        // AbstractClass 0x410410.
        sum.add_word(word(0x10));sum.add_bool(byte(0x20));
        if(rtti==28||rtti==27||rtti==33||rtti==30||rtti==9||rtti==5) {
            // AbstractTypeClass 0x410BE0.
            string(0x24);string(0x64);string(0x3d);
        }
        switch(rtti) {
        case 26:sum.add_word(word(0x2c));break; // Script 0x6914E0
        case 9: // BulletType 0x46C560
            for(size_t offset:{0x294,0x29a,0x29b,0x29c,0x29d,0x29e,0x29f,0x2a0,0x2a1,0x2a2,0x2a3,0x2a4,0x2a5,0x2a6,0x2a7})
                sum.add_bool(byte(offset));
            if(raw.size()<0x2d0)throw std::runtime_error("missing CRC double");
            sum.add_bytes(raw.data()+0x2c8,8);
            for(size_t offset:{0x2d0,0x2dc,0x2f0})sum.add_word(word(offset));
            sum.add_bool(byte(0x2f7));break;
        case 5: // AnimType 0x4289D0
            sum.add_word(word(0x364));
            for(size_t offset:{0x362,0x369,0x36a,0x36b,0x36c,0x36d,0x36f,0x370,0x371,0x372})
                sum.add_bool(byte(offset));
            sum.add_word(word(0x298));
            if(raw.size()<0x2b0)throw std::runtime_error("missing CRC double");
            sum.add_bytes(raw.data()+0x2a8,8);
            sum.add_bool(byte(0x357));
            for(size_t offset:{0x2b0,0x2b4,0x2b8,0x2bc,0x2c0,0x2f8,0x2fc,0x2d0,0x2d4,0x2d8,0x2dc,0x2e0,0x2ec})
                sum.add_word(word(offset));
            sum.add_bool(byte(0x35b));break;
        case 28:sum.add_word(word(0xa8));break; // Side 0x6A4710
        case 27:sum.add_word(word(0xa0));break; // ScriptType 0x691E00
        case 33:sum.add_word(word(0x98));sum.add_word(word(0x9c));break;
        case 30:
            sum.add_word(word(0x294));sum.add_bool(byte(0x2a0));sum.add_bool(byte(0x2a1));
            sum.add_word(word(0x298));sum.add_word(word(0x29c));break;
        case 55:
            sum.add_short(word(0x24));sum.add_short(word(0x26));
            sum.add_word(word(0x28));sum.add_word(word(0x2c));sum.add_word(word(0x30));break;
        case 54:break; // LightSource only calls AbstractClass.
        }
    } catch(const std::runtime_error&) {return false;}
    running=sum;return true;
}
}
