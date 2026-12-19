#pragma once
#include "NativeObjectChecksum.h"
#include <map>
namespace fuckre {
enum class FieldKind {Byte, Bool, Bytes, String, Indirect};
struct ChecksumField {FieldKind kind;uint16_t offset,length;};
struct TypeFields {uint32_t rtti;bool techno_type;const ChecksumField* fields;size_t count;};
#include "TypeChecksumFields.generated.h"

// A type is initialized once from its AbstractType prefix. Replaying each
// overload separately preserves the partial buffer across category members.
inline bool native_type_checksum(uint32_t rtti,const Bytes& raw,
                                 const std::map<uint32_t,Bytes>& external,NativeChecksum& running) {
    const TypeFields* recipe=nullptr;
    for(const auto& type:type_fields)if(type.rtti==rtti){recipe=&type;break;}
    if(!recipe)return native_object_checksum(rtti,raw,running);
    NativeChecksum sum=running;
    auto apply=[&](const ChecksumField* fields,size_t count){
        for(size_t i=0;i<count;++i) {
            const auto& field=fields[i];
            size_t offset=field.offset;
            if(offset>=raw.size())return false;
            const auto* data=raw.data()+offset;
            if(field.kind==FieldKind::String) {
                auto end=std::find(raw.begin()+offset,raw.end(),0);
                if(end==raw.end())return false;
                sum.add_bytes(data,size_t(end-(raw.begin()+offset)));
            } else if(field.kind==FieldKind::Indirect) {
                if(raw.size()-offset<4)return false;
                uint32_t address=get32(raw,offset);
                if(!address)continue; // 0x4A1DE0 explicitly skips null buffers
                auto it=external.find(address);
                if(it==external.end() || it->second.size()<field.length)return false;
                sum.add_bytes(it->second.data(),field.length);
            } else {
                if(field.length>raw.size()-offset)return false;
                if(field.kind==FieldKind::Bool)sum.add_bool(*data);
                else if(field.kind==FieldKind::Byte)sum.add_byte(*data);
                else sum.add_bytes(data,field.length);
            }
        }
        return true;
    };
    static constexpr ChecksumField prefix[]={
        {FieldKind::Bytes,0x10,4},{FieldKind::Bool,0x20,1},
        {FieldKind::String,0x24,0},{FieldKind::String,0x64,0},{FieldKind::String,0x3d,0}
    };
    if(!apply(prefix,5))return false;
    if(recipe->techno_type && !apply(fields_0,sizeof(fields_0)/sizeof(ChecksumField)))return false;
    if(!apply(recipe->fields,recipe->count))return false;
    running=sum;return true;
}
}
