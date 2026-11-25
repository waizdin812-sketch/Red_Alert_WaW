#include "NativeRng.h"
#include <cassert>
#include <cstdio>
int main() {
    fuckre::Bytes rng(1012);
    auto set=[&](size_t offset,uint32_t value) {
        for(unsigned i=0;i<4;++i)rng[offset+i]=static_cast<unsigned char>(value>>(8*i));
    };
    set(4,249);set(8,2);set(12+249*4,0x12345678);set(12+2*4,0xfedcba98);
    const auto original=rng;
    assert(fuckre::preview_native_rng(rng)==0xece8ece0u);
    assert(rng==original);
    rng[0]=1;assert(fuckre::preview_native_rng(rng)==0);
    rng[0]=0;set(4,250);
    bool rejected=false;
    try {fuckre::preview_native_rng(rng);} catch(const std::runtime_error&) {rejected=true;}
    assert(rejected);
    std::puts("PASS: native RNG preview, no state mutation, disabled RNG, invalid indices");
}
