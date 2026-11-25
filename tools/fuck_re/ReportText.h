#pragma once
#include "HistoryRing.h"
#include <string>
namespace fuckre {
inline std::string archived_name(const Bytes& data,size_t at,size_t units) {
    std::string text;
    for(size_t end=std::min(data.size(),at+2*units);at+1<end;){
        auto next=[&](){uint32_t u=data[at]+256u*data[at+1];at+=2;return u;};
        uint32_t u=next();if(!u)break;
        if(u>=0xd800&&u<=0xdbff && at+1<end && (data[at+1]&0xfc)==0xdc)
            u=0x10000+((u-0xd800)<<10)+(next()-0xdc00);
        if((u>=0xd800&&u<=0xdfff)||u<32)u=0xfffd;
        if(u<128){text+=char(u);continue;}
        unsigned n=u<0x800?2:u<0x10000?3:4;
        text+=char((n==2?0xc0:n==3?0xe0:0xf0)|(u>>(6*(n-1))));
        while(--n)text+=char(0x80|((u>>(6*(n-1)))&63));
    }
    return text;
}
inline uint32_t layer_coordinate(uint32_t x,uint32_t y) {
    return uint32_t(int32_t(x)/10)+(uint32_t(int32_t(y)/10)<<16);
}
inline uint32_t layer_accumulate(uint32_t running,uint32_t coordinate,uint32_t rtti){
    return ((running<<1)|(running>>31))+coordinate+rtti;
}
}
