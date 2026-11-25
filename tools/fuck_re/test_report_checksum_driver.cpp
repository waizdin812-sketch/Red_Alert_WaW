#include "NativeReportChecksum.h"
#include <iostream>
using namespace fuckre;
int main(){
    unsigned type,session,frame;
    std::string hex;
    NativeChecksum sum;
    while(std::cin>>type>>session>>frame>>hex){
        if(!type){sum.reset();continue;}
        Bytes raw;
        for(size_t i=0;i<hex.size();i+=2)raw.push_back(uint8_t(std::stoul(hex.substr(i,2),nullptr,16)));
        auto id=[](uint32_t a,uint32_t& value){value=123;return a==0x150000;};
        auto identity=[&](uint32_t a,uint32_t& uid,uint32_t& t){t=14;return id(a,uid);};
        auto read=[](uint32_t a,uint32_t& v){
            if(a==0x1500b8){v=11;return true;}
            if(a>=0x160000 && a<0x160040){v=0x51723u+a;return true;}
            if(a>=0x161000 && a<0x161010){v=0x150000;return true;}
            return false;
        };
        const auto* recipe=report_crc::recipe(type);
        if(!recipe)return 2;
        bool ok=report_crc::calculate(*recipe,raw,session,frame,id,identity,read,sum);
        std::cout<<ok<<' '<<sum.value()<<' '<<sum.pending()<<' '<<sum.buffer_word()<<'\n';
    }
}
