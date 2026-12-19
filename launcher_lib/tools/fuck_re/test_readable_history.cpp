#include "ReadableHistory.h"
#include <cassert>
#include <string>
using namespace fuckre;
static void set(Bytes& b, size_t offset, uint32_t value) {
    assert(offset+4<=b.size());
    for(unsigned i=0;i<4;++i)b[offset+i]=static_cast<unsigned char>(value>>(8*i));
}
static Bytes sample(unsigned frame) {
    Bytes unit(1760),type(3696),attacker(1776);
    set(unit,0,8266404);set(unit,0x10,100);set(unit,0x6c4,0x2000);
    set(unit,0xac,frame==1?5:2);set(unit,0xb4,~0u);
    set(unit,0x9c,100+frame);set(unit,0x6c,500);
    set(unit,0x388,16384);set(unit,0x38c,0);set(unit,0x390,0);
    set(unit,0x398,16);set(unit,0x39c,1024);
    set(type,0,8267880);std::memcpy(type.data()+0x24,"HIND",5);
    set(attacker,0,8302680);set(attacker,0x10,200);
    set(attacker,0x2b4,frame==1?0:0x1000);
    Bytes out;for(auto v:{0x32485246u,frame,123u,0u,3u})put32(out,v);
    auto group=[&](unsigned g,unsigned address,const Bytes& data){
        put32(out,g);put32(out,1);put32(out,address);put32(out,data.size());
        out.insert(out.end(),data.begin(),data.end());
    };
    group(9,0x1000,unit);group(8,0x2000,type);group(5,0x3000,attacker);
    for(auto v:{0x33585445u,1u,1052u})put32(out,v);
    out.resize(out.size()+1052);
    for(auto v:{0x33434f4cu,0u,0x33545845u,0u,0x33464552u,2u,
                0x4000u,3u,321u,15u,0x5000u,2u,0u,6u})put32(out,v);
    return out;
}
int main() {
    FILE* f=std::tmpfile();assert(f);ReadableHistory report;
    for(unsigned frame=1;frame<=3;++frame)report.write(f,sample(frame),0);
    report.finish(f);
    std::rewind(f);std::string text;char buffer[2048];size_t n;
    while((n=std::fread(buffer,1,sizeof(buffer),f)))text.append(buffer,n);
    std::fclose(f);
    assert(text.find("reference address=0x00004000 valid=3 uid=321 rtti=15")!=std::string::npos);
    assert(text.find("reference address=0x00005000 valid=2 uid=unavailable rtti=6")!=std::string::npos);
    assert(text.find("type=HIND")!=std::string::npos);
    assert(text.find("mission=Guard")!=std::string::npos);
    assert(text.find("mission=Move")!=std::string::npos);
    assert(text.find("behavior frame=2-3 type=HIND")!=std::string::npos);
    assert(text.find("pos=102,0,0")!=std::string::npos);
    assert(text.find("relation=locked_by")!=std::string::npos);
    assert(text.find("change=state")!=std::string::npos);
    assert(text.find("target_type=HIND")!=std::string::npos);
    assert(text.find("facing=North")!=std::string::npos);
    assert(text.find("facing_current_raw=2048 facing256=8")!=std::string::npos);
    bool rejected=false;try {auto bad=sample(4);bad.pop_back();report.write(nullptr,bad,0);}
    catch(const std::runtime_error&){rejected=true;}assert(rejected);
    std::puts("PASS: readable HIND state, mission changes, reverse target relation, truncated frame");
}
