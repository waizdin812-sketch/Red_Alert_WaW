#include "ExternalState.h"
#include <cassert>
#include <cstdio>
using namespace fuckre;
int main() {
    Bytes object(0x520);std::map<uint32_t,Bytes> blocks;
    auto set=[&](size_t off,uint32_t n){for(unsigned i=0;i<4;++i)object[off+i]=n>>(8*i);};
    set(0xe4,0x1000);set(0xe8,3);
    set(0x444,0x2000);set(0x45c,0x3000);set(0x468,2);
    set(0x474,0x4000);set(0x480,1);
    unsigned reads=0;
    auto read=[&](uint32_t address,void* target,size_t n){
        ++reads;auto p=static_cast<unsigned char*>(target);
        for(size_t i=0;i<n;++i)p[i]=static_cast<unsigned char>(address/0x1000+i);
        return true;
    };
    assert(capture_techno_arrays(object,read,blocks));
    assert(reads==4 && blocks.at(0x1000).size()==12 && blocks.at(0x3000).size()==8);
    assert(blocks.at(0x1000)[0]==1 && blocks.at(0x1000)[11]==12);
    set(0xe8,100001);reads=0;blocks.clear();
    assert(!capture_techno_arrays(object,read,blocks));assert(reads==3);
    set(0xe8,3);set(0xe4,0xfffffffcu);reads=0;
    assert(!capture_techno_arrays(object,read,blocks));assert(reads==3);
    auto failed=[](uint32_t,void*,size_t){return false;};blocks.clear();
    assert(!capture_techno_arrays(object,failed,blocks)&&blocks.empty());
    std::puts("PASS: external arrays, count limits, address overflow and read failure");
}
