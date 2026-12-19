#include "ReferenceIdentity.h"
#include <cassert>
#include <cstring>
#include <map>
int main() {
    std::map<uint32_t,unsigned char> memory;
    auto bytes=[&](uint32_t a,std::initializer_list<unsigned char> b){for(auto v:b)memory[a++]=v;};
    auto word=[&](uint32_t a,uint32_t v){for(unsigned i=0;i<4;++i)memory[a+i]=v>>(8*i);};
    auto read=[&](uint32_t a,void* out,size_t n){
        auto p=static_cast<unsigned char*>(out);
        for(size_t i=0;i<n;++i){auto f=memory.find(a+i);if(f==memory.end())return false;p[i]=f->second;}return true;
    };
    word(0x1000,0x2000);word(0x1004,0x3000);word(0x1010,0xf1234567);
    word(0x2010,0);word(0x202c,0x4000);word(0x3010,0x5000);
    bytes(0x4000,{0xb8,15,0,0,0,0xc3});
    bytes(0x5000,{0x8b,0x44,0x24,0x04,0x8b,0x40,0x0c,0xc2,0x04,0});
    auto id=fuckre::capture_reference_identity(0x1000,read);
    assert(id.valid==3 && id.uid==0xf1234567 && id.rtti==15);
    memory[0x5000]=0xe9;id=fuckre::capture_reference_identity(0x1000,read);
    assert(id.valid==2 && id.uid==0 && id.rtti==15);
    memory[0x4000]=0xe9;id=fuckre::capture_reference_identity(0x1000,read);assert(id.valid==0);
    assert(fuckre::capture_reference_identity(0xfffffff0,read).valid==0);
    assert(fuckre::capture_reference_identity(0,read).valid==0);
}
