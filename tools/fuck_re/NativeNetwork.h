#pragma once
#include "HistoryRing.h"
namespace fuckre {
// 0x64E091 prints local interface addresses. The IPX implementation reports
// zero, the UDP implementation exposes a counted vector of address pointers.
template<class Read>
bool local_addresses(Read read,std::vector<uint32_t>& result) {
    auto word=[&](uint32_t a,uint32_t& v){return read(a,&v,4);};
    uint32_t net=0,vt=0,count_fn=0,item_fn=0,count=0,array=0;
    if(!word(0x887628,net))return false;
    if(!net)return true;
    if(net>0xffffffffu-0x3f564 || !word(net,vt) || vt>0xffffffffu-0x50 ||
       !word(vt+0x48,count_fn) || !word(vt+0x4c,item_fn))return false;
    if(count_fn==0x7b1740 && item_fn==0x7b1750)return true;
    if(count_fn!=0x7b4140 || item_fn!=0x7b4150 || !word(net+0x3f560,count))return false;
    if(int32_t(count)<=0)return true;
    if(count>65536 || !word(net+0x3f554,array) || !array || array>0xffffffffu-count*4)return false;
    for(uint32_t i=0;i<count;++i){
        uint32_t pointer=0,ip=0;
        if(!word(array+i*4,pointer))return false;
        if(!pointer)continue;
        if(!word(pointer,ip))return false;
        result.push_back(ip);
    }
    return true;
}
}
