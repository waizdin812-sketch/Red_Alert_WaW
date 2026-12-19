#pragma once
#include "NativeTypeChecksum.h"
#include "NativeBaseChecksum.h"
#include <initializer_list>

namespace fuckre {
// Field lists for the report routines with references, counted arrays or
// conditional inputs. Capture and replay visit the same dependency list.
namespace report_crc {
enum class Base {Abstract,Type,Object};
enum class Kind {Word,Bool,Byte,UnsignedByte,Short,Double,String,Buffer,Timer,Reference,Required,ReferenceType,ReferenceArray,HouseTypeIndex,BaseNodes};
struct Field {Kind kind;uint16_t offset;uint16_t size=1;};
struct Recipe {uint32_t rtti;Base base;std::initializer_list<Field> fields;};
constexpr Field w(int off,int count=1){return {Kind::Word,uint16_t(off),uint16_t(count)};}
constexpr Field b(int off,int count=1){return {Kind::Bool,uint16_t(off),uint16_t(count)};}
constexpr Field d(int off,int count=1){return {Kind::Double,uint16_t(off),uint16_t(count)};}
constexpr Field r(int off){return {Kind::Reference,uint16_t(off)};}
constexpr Field required(int off){return {Kind::Required,uint16_t(off)};}
constexpr Field timer(int off){return {Kind::Timer,uint16_t(off)};}
constexpr Field byte(int off){return {Kind::Byte,uint16_t(off)};}
constexpr Field as_word(int off){return {Kind::UnsignedByte,uint16_t(off)};}
constexpr Field buffer(int off,int size){return {Kind::Buffer,uint16_t(off),uint16_t(size)};}
inline const Recipe* recipe(uint32_t rtti){
    static const Recipe recipes[]={
        {4,Base::Object,{r(0xcc),w(0xd0),w(0x124),w(0xfc,3),w(0x184),d(0x188),w(0x190),b(0x194),as_word(0x195),b(0x196,2),b(0x19b,2),b(0x19e)}},
        {8,Base::Object,{}},{22,Base::Object,{}},
        {12,Base::Abstract,{b(0x70),b(0x5d),w(0x60,2),r(0x58),w(0x68),required(0x6c)}},
        {13,Base::Abstract,{w(0x184),{Kind::HouseTypeIndex,0x34},d(0x188,9),b(0x1ec),b(0x1ee,2),b(0x1f2),b(0x1f5),w(0x24c,2),w(0x27c),timer(0x280),timer(0x28c),timer(0x298),w(0x2e8),w(0x2f0,3),w(0x30c,2),w(0x5378,3),w(0x5388),w(0x5384),w(0x538c),w(0x53a4,2),b(0x241),w(0x548c),w(0x5600),{Kind::BaseNodes,0x5700}}},
        {14,Base::Type,{w(0xb8,3),d(0xc8,7),{Kind::String,0x1a0},byte(0x1a4),b(0x1a5)}},
        {19,Base::Object,{d(0xb0),w(0xb8,6),d(0xd0),b(0xd8),w(0xdc),r(0xe0),r(0xe4)}},
        {23,Base::Type,{w(0x2dc,2),w(0x2e8,8),b(0x308),byte(0x309),byte(0x30a),byte(0x30b),as_word(0x30d),as_word(0x30e),b(0x30f),w(0x310,2),d(0x2b0)}},
        {24,Base::Object,{{Kind::ReferenceArray,0xc0},r(0xe0),r(0xe4),w(0xe8,2)}},
        {34,Base::Abstract,{required(0x24),required(0x2c),r(0x38),w(0x48,2),r(0x54),timer(0x58),timer(0x64),r(0x70),b(0x77,10),b(0x82,2),buffer(0x88,24)}},
        {35,Base::Type,{w(0x9c),b(0xa8,10),w(0xb4,3),{Kind::ReferenceType,0xc4},r(0xc4),w(0xcc),r(0xd0),w(0xd4,3),r(0xe0),r(0xe4)}},
        {38,Base::Abstract,{required(0x24),r(0x28),b(0x30),b(0x44),timer(0x34),w(0x40)}},
        {39,Base::Type,{required(0xa4),r(0xa8),r(0xac),r(0xb0)}},
        {41,Base::Object,{w(0x100),required(0x104),r(0x108),required(0x10c),b(0x110),b(0x13c),w(0x140)}},
        {44,Base::Abstract,{required(0x24),r(0x28),b(0x34)}},
        {45,Base::Type,{w(0x9c)}},
        {46,Base::Type,{w(0x9c),w(0xa8),w(0xb8,3),w(0xe4,2)}},
        {47,Base::Abstract,{r(0x28),w(0x2c),r(0x30),r(0x4c),r(0x50),w(0x90)}},
        {48,Base::Abstract,{r(0x28),w(0x2c),r(0x30),w(0x34)}},
        {49,Base::Type,{w(0x98),b(0x130),b(0x145,3),b(0x149),b(0x14d),w(0x9c),r(0xa0),w(0xa4,2),r(0xac),w(0xb0,2),w(0xcc),w(0xe8),w(0x104),b(0x129),b(0x12e),byte(0x14e),b(0x14c),b(0x12d),b(0x148),b(0x12f),b(0x12a,3)}},
        {50,Base::Type,{b(0x144),b(0x147,13),d(0x98),w(0x100),d(0xf8),b(0x17b),w(0x17c,4),buffer(0x15c,16),d(0xa0,11),w(0x114),w(0x120)}},
        {51,Base::Abstract,{w(0x24),w(0x38)}},
        {53,Base::Abstract,{{Kind::Short,0x24,4},w(0x2c),w(0x30,100),w(0x1c0)}}
    };
    for(const auto& row:recipes)if(row.rtti==rtti)return &row;
    return nullptr;
}

template<class Reference,class Block>
bool dependencies(const Recipe& recipe,const Bytes& raw,Reference ref,Block block){
    auto word=[&](size_t at){return get32(raw,at);};
    bool valid=true;
    if(recipe.base==Base::Object)for(size_t at:{0x30,0x34})ref(word(at),1);
    for(const auto& f:recipe.fields){
        switch(f.kind){
        case Kind::Required: if(!word(f.offset))valid=false; [[fallthrough]];
        case Kind::Reference:ref(word(f.offset),1);break;
        case Kind::ReferenceType:ref(word(f.offset),2);break;
        case Kind::HouseTypeIndex:{
            auto country=word(f.offset);
            if(!country || country>0xffffffffu-0xbc || !block(country+0xb8,4))valid=false;
            break;
        }
        case Kind::BaseNodes:case Kind::ReferenceArray:{
            bool nodes=f.kind==Kind::BaseNodes;
            auto array=word(f.offset+(nodes?8:0));
            int32_t count=int32_t(word(f.offset+(nodes?0x14:0xc)));
            if(count<=0)break;
            unsigned stride=nodes?16:4;
            if(count>100000 || !array || array>0xffffffffu-uint32_t(count)*stride){valid=false;break;}
            const Bytes* data=block(array,uint32_t(count)*stride);
            if(!data){valid=false;break;}
            if(!nodes)for(size_t at=0;at<uint32_t(count)*4;){
                uint32_t address=get32(*data,at);if(!address)valid=false;ref(address,1);
            }
            break;
        }
        default:break;
        }
    }
    return valid;
}

template<class Id,class Identity,class Read>
bool calculate(const Recipe& recipe,const Bytes& raw,uint32_t session,uint32_t frame,Id id,Identity identity,Read read,NativeChecksum& running){
    NativeChecksum sum=running;
    auto word=[&](size_t at){return get32(raw,at);};
    auto string=[&](size_t at){
        if(at>=raw.size())return false;
        auto end=std::find(raw.begin()+at,raw.end(),0);
        if(end==raw.end())return false;
        sum.add_bytes(raw.data()+at,size_t(end-(raw.begin()+at)));return true;
    };
    try {
        if(recipe.base==Base::Object){
            if(!native_base_checksum(raw,session,frame,false,id,sum))return false;
        }else{
            sum.add_word(word(0x10));sum.add_bool(raw.at(0x20));
            if(recipe.base==Base::Type && !(string(0x24)&&string(0x64)&&string(0x3d)))return false;
        }
        for(const auto& f:recipe.fields){
            size_t at=f.offset;
            switch(f.kind){
            case Kind::Word:for(unsigned i=0;i<f.size;++i)sum.add_word(word(at+4*i));break;
            case Kind::Short:for(unsigned i=0;i<f.size;++i)sum.add_short(word(at+2*i));break;
            case Kind::Double:
                if(at+8*f.size>raw.size())return false;
                for(unsigned i=0;i<f.size;++i)sum.add_bytes(raw.data()+at+i*8,8);
                break;
            case Kind::Bool:for(unsigned i=0;i<f.size;++i)sum.add_bool(raw.at(at+i));break;
            case Kind::Byte:sum.add_byte(raw.at(at));break;
            case Kind::UnsignedByte:sum.add_word(raw.at(at));break;
            case Kind::String:if(!string(at))return false;break;
            case Kind::Buffer:if(at+f.size>raw.size())return false;sum.add_bytes(raw.data()+at,f.size);break;
            case Kind::Timer:{
                uint32_t start=word(at),left=word(at+8),elapsed=frame-start;
                if(start!=0xffffffffu)left=int32_t(elapsed)<int32_t(left)?left-elapsed:0;
                sum.add_word(left);break;
            }
            case Kind::Reference:case Kind::Required:case Kind::ReferenceType:{
                uint32_t address=word(at),uid=0,rtti=0;
                if(!address){if(f.kind==Kind::Required)return false;break;}
                if(f.kind==Kind::ReferenceType){
                    if(!identity(address,uid,rtti))return false;
                    sum.add_word(rtti);
                }else{
                    if(!id(address,uid))return false;
                    sum.add_word(uid);
                }
                break;
            }
            case Kind::HouseTypeIndex:{
                uint32_t country=word(at),index;
                if(!country || country>0xffffffffu-0xbc || !read(country+0xb8,index))return false;
                sum.add_word(index);break;
            }
            case Kind::BaseNodes:case Kind::ReferenceArray:{
                bool nodes=f.kind==Kind::BaseNodes;
                if(nodes && word(at)!=0x7e3880)return false;
                uint32_t addr=word(at+(nodes?8:0)),count=word(at+(nodes?0x14:0xc));
                if(nodes)sum.add_word(count);
                if(int32_t(count)<=0)break;
                unsigned stride=nodes?16:4;
                if(!addr||count>100000||addr>0xffffffffu-count*stride)return false;
                for(unsigned i=0;i<count;++i,addr+=stride){
                    uint32_t value=0,uid=0;
                    if(!read(addr,value))return false;
                    if(nodes){
                        sum.add_word(value);if(!read(addr+4,value))return false;
                        sum.add_short(value);sum.add_short(value>>16);
                    }else{
                        if(!id(value,uid))return false;
                        sum.add_word(uid);
                    }
                }
                break;
            }
            }
        }
    }catch(const std::exception&){return false;}
    running=sum;return true;
}
}
}
