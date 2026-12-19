#include <windows.h>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <string>
static void put(uint32_t address,uint32_t value){std::memcpy(reinterpret_cast<void*>(address),&value,4);}
static uint32_t address(void* value){return static_cast<uint32_t>(reinterpret_cast<uintptr_t>(value));}
// This fixture is linked at 0x400000. Its dedicated section owns the native
// getter addresses; never overwrite an unrelated Wine mapping.
__attribute__((section(".fixture"),used)) static unsigned char fixture[0x800000]={1};
static void verify_expanded() {
    FILE* f=std::fopen("expanded.txt","rb");assert(f);
    std::string text;char buffer[16384];size_t n;
    while((n=std::fread(buffer,1,sizeof(buffer),f)))text.append(buffer,n);
    std::fclose(f);
    assert(text.find("TrkNum=40 TrkInd=80 SpdAcc=120")!=std::string::npos);
    assert(text.find("complete_consecutive=40")!=std::string::npos);
    assert(text.find("native_crc group=\"Unit CRCs\" index=0 status=unavailable")==std::string::npos);
    assert(text.find("native_crc group=\"Unit CRCs\" index=0 value=")!=std::string::npos);
    assert(text.find("uid=306 rtti=40")!=std::string::npos);
    assert(text.find("uid=345 rtti=40")!=std::string::npos);
    assert(text.find("READABLE_ERROR")==std::string::npos);
}
int main(int argc,char** argv) {
    assert(argc==2);
    if(!std::strcmp(argv[1],"--verify-expanded")) {verify_expanded();return 0;}
    assert(address(fixture)<=0x4b4c00 && address(fixture)+sizeof(fixture)>0x4b4c30);
    assert(address(fixture)+sizeof(fixture)>=0xc00000);
    const unsigned offsets[]={0x54,0x58,0x48};
    for(unsigned i=0;i<3;++i) {
        unsigned char code[]={0x8b,0x44,0x24,4,0x8b,0x40,static_cast<unsigned char>(offsets[i]),0xc2,4,0};
        std::memcpy(reinterpret_cast<void*>(0x4b4c00+16*i),code,sizeof(code));
    }
    auto block=static_cast<unsigned char*>(VirtualAlloc(nullptr,0x10000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(block);
    auto unit=address(block),loco=unit+0x2000,vt=unit+0x3000,array=unit+0x4000;
    put(unit,8346736);put(unit+0x10,998);put(unit+0x674,loco);put(loco,vt);
    for(unsigned i=0;i<3;++i)put(vt+0xbc+4*i,0x4b4c00+16*i);
    // Independent type and radio/target references are deliberately outside
    // the global membership array. Only the recorder can archive their IDs.
    auto type=unit+0x6000,peer=unit+0x6100,refs=unit+0x6400,amount=unit+0x6500;
    auto secondary=unit+0x6600,primary=unit+0x6700;
    const unsigned char fetch[]={0x8b,0x44,0x24,4,0x8b,0x40,0x0c,0xc2,4,0};
    std::memcpy(reinterpret_cast<void*>(unit+0x6800),fetch,sizeof(fetch));
    const unsigned char rtti[]={0xb8,40,0,0,0,0xc3};
    std::memcpy(reinterpret_cast<void*>(unit+0x6820),rtti,sizeof(rtti));
    put(secondary+0x10,unit+0x6800);put(primary+0x2c,unit+0x6820);
    for(auto object:{type,peer}){put(object,primary);put(object+4,secondary);}
    put(type+0x10,172);put(peer+0x10,305);
    put(unit+0x6c4,type);put(refs,peer);
    put(unit+0x45c,refs);put(unit+0x444,amount);put(unit+0x468,1);
    put(unit+0x474,refs);put(unit+0x480,1);
    put(0x822d80,0xe7f);
    put(array,unit);put(9126152+4,array);put(9126152+16,1);
    put(0xa8b230,unit+0x5000);
    HMODULE dll=LoadLibraryA(argv[1]);assert(dll);
    auto record=reinterpret_cast<void(__cdecl*)(unsigned)>(GetProcAddress(dll,"FuckRE_RecordFrame"));
    auto dump=reinterpret_cast<void(__cdecl*)(unsigned,const char*)>(GetProcAddress(dll,"FuckRE_ReportMismatch"));
    assert(record&&dump);DeleteFileA("DEBUG.txt");
    for(unsigned frame=1;frame<=40;++frame) {
        put(loco+0x54,frame);put(loco+0x58,2*frame);put(loco+0x48,3*frame);
        put(amount,frame*7);put(peer+0x10,305+frame);record(frame);
    }
    assert(GetFileAttributesA("DEBUG.txt")==INVALID_FILE_ATTRIBUTES);
    dump(41,"motion-test");
    assert(FreeLibrary(dll));
    std::puts("PASS: 40 complete frames, motion capture, no normal disk writes, readable motion export");
}
