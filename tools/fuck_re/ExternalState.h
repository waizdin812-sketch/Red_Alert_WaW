#pragma once
#include "HistoryRing.h"
#include <map>
namespace fuckre {
// Addressed buffers needed by native Techno/Radio checksums. Preserve order,
// including null entries; a count without its array cannot reproduce the CRC.
template<class Read>
bool capture_techno_arrays(const Bytes& object,Read read,std::map<uint32_t,Bytes>& blocks) {
    bool complete=true;
    for(auto pair:{std::pair<size_t,size_t>{0xe4,0xe8},{0x444,0x468},{0x45c,0x468},{0x474,0x480}}) {
        size_t at=pair.first;uint32_t address=get32(object,at);
        at=pair.second;uint32_t count=get32(object,at);
        if(int32_t(count)<=0)continue;
        if(!address||count>100000||address>0xffffffffu-count*4){complete=false;continue;}
        Bytes data(size_t(count)*4);
        if(!read(address,data.data(),data.size())){complete=false;continue;}
        auto found=blocks.find(address);
        if(found==blocks.end()||found->second.size()<data.size())blocks[address]=std::move(data);
    }
    return complete;
}
}
