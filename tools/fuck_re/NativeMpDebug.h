#pragma once
#include "HistoryRing.h"
#include <array>

namespace fuckre {
// The optional -MPDEBUG writer takes a slot index (0..255) in ECX.
// Each slot has an inline header and a separately allocated record buffer.
// Copy only the portions used by 0x6516F0, never unused allocation capacity.
constexpr uint32_t mp_slot_magic=0x3153504d;
constexpr uint32_t mp_header_size=0x33c;
inline const char* mp_group_name(unsigned group) {
    static const char* names[]={"Infantry","Unit","Aircraft","Building",
        "MapLayer0","MapLayer1","MapLayer2","MapLayer3","MapLayer4","LogicLayer"};
    return names[group];
}
template<class Read>
bool archive_mp_slot(uint32_t frame,uint32_t selected,Read read,Bytes& out) {
    unsigned char enabled=0;
    if(!read(0xb04880,&enabled,1))return false;
    if(!enabled && selected==~0u)return true;
    uint32_t index=selected==~0u?frame%256:selected;
    if(index>=256)return false;
    Bytes header(mp_header_size);
    if(!read(0xac6660+index*mp_header_size,header.data(),header.size()))return false;
    auto word=[&](size_t at){return get32(header,at);};
    put32(out,mp_slot_magic);put32(out,index);
    auto stored_frame=word(8),base=word(0x334);
    if(!base || (selected==~0u && stored_frame!=frame)){
        put32(out,0);return true; // Game did not populate this historical slot.
    }
    const size_t start=out.size();
    put32(out,mp_header_size);
    out.insert(out.end(),header.begin(),header.end());
    uint64_t limit=uint64_t(base)+word(0x338);
    uint64_t units=word(0x300);
    for(unsigned i=0;i<10;++i){
        const bool unit=i<4;
        auto count=word(unit?0x2f0+4*i:i==9?0x32c:0x304+4*(i-4));
        uint64_t address=unit?units:word(i==9?0x330:0x318+4*(i-4));
        uint64_t bytes=uint64_t(count)*(unit?0x68u:0x28u);
        if(unit)units+=bytes;
        if(count>100000 || (bytes && (address<base || address+bytes>limit || address+bytes>0x100000000ull))){
            out.resize(start);put32(out,0);return false;
        }
        put32(out,count);
        if(bytes){
            auto at=out.size();out.resize(at+size_t(bytes));
            if(!read(uint32_t(address),out.data()+at,size_t(bytes))){
                out.resize(start);put32(out,0);return false;
            }
        }
    }
    return true;
}
}
