#include "ReadableHistory.h"
#include <cassert>
using namespace fuckre;
int main() {
    Bytes raw;for(auto v:{0x32485246u,1u,0u,0u,1u,39u,3u})put32(raw,v);
    Bytes side(224,0);size_t at=0;
    auto set=[&](size_t offset,uint32_t value){for(unsigned i=0;i<4;++i)side[offset+i]=value>>(8*i);};
    set(0,8335040);set(0x10,123);std::memcpy(side.data()+0x24,"Allied",7);
    NativeChecksum expected;assert(native_object_checksum(28,side,expected));
    for(unsigned i=0;i<3;++i) {
        put32(raw,0x1000+0x100*i);
        if(i==1){put32(raw,0xffffffff);continue;}
        put32(raw,side.size());raw.insert(raw.end(),side.begin(),side.end());
    }
    FILE* f=std::tmpfile();assert(f);ReadableHistory report;report.write(f,raw,1);
    std::rewind(f);std::string text;char bytes[4096];size_t n;
    while((n=std::fread(bytes,1,sizeof(bytes),f)))text.append(bytes,n);
    std::fclose(f);
    char value[100];std::snprintf(value,sizeof(value),"index=0 value=%08x cumulative=1",expected.value());
    assert(text.find(value)!=std::string::npos);
    assert(text.find("index=1 status=unavailable cumulative=1")!=std::string::npos);
    assert(text.find("index=2 status=unavailable cumulative=1")!=std::string::npos);
    (void)at;
    std::puts("PASS: native CRC output and unavailable cumulative suffix after a missing object");
}
