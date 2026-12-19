// Standalone Win32 smoke: synthetic game arrays, no game process required.
#include <windows.h>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <string>
static void put(uint32_t address,uint32_t value){std::memcpy(reinterpret_cast<void*>(address),&value,4);}
static void verify_expanded() {
    FILE* log=std::fopen("expanded.txt","rb");assert(log);
    std::string text;char block[4096];size_t n;
    while((n=std::fread(block,1,sizeof(block),log)))text.append(block,n);
    std::fclose(log);
    assert(text.find("OffendingEvent Type=28 Frame=51735 ID=3 CRC=c041863e CommandCount=1405 Delay=15")!=std::string::npos);
    assert(text.find("OffendingEvent Type=28 Frame=51735 ID=-1 CRC=c041863e CommandCount=1405 Delay=15")!=std::string::npos);
    assert(text.find("OffendingEvent status=unreadable")!=std::string::npos);
    assert(text.find("mpdebug slot=7 frame=7 crc=12345678 random=-2")!=std::string::npos);
    assert(text.find("mpdebug_members slot=7 group=Unit count=1")!=std::string::npos);
}
int main(int argc,char** argv) {
    assert(argc==2 || argc==3);
    if(!std::strcmp(argv[1],"--verify-expanded")) {verify_expanded();return 0;}
    HMODULE dll=LoadLibraryA(argv[1]);assert(dll);
    auto record=reinterpret_cast<void(__cdecl*)(unsigned)>(GetProcAddress(dll,"FuckRE_RecordFrame"));
    auto mismatch=reinterpret_cast<void(__cdecl*)(unsigned,const char*)>(GetProcAddress(dll,"FuckRE_ReportMismatch"));
    auto tracked=reinterpret_cast<int(__cdecl*)(const char*)>(GetProcAddress(dll,"FuckRE_IsTrackedType"));
    struct Handshake {int size,hooks;uint32_t checksum,exe_size,timestamp,crc;int capacity;char* message;};
    auto handshake=reinterpret_cast<HRESULT(__cdecl*)(Handshake*)>(GetProcAddress(dll,"SyringeHandshake"));
    assert(record && mismatch && tracked && handshake);
    Handshake handshake_data={sizeof(Handshake),4,0,0,0,0,0,nullptr};
    SetEnvironmentVariableA("WAW_ENABLE_FUCK_RE",nullptr);
    assert(handshake(&handshake_data)==S_OK);
    SetEnvironmentVariableA("WAW_ENABLE_FUCK_RE","0");
    assert(handshake(&handshake_data)==S_FALSE);
    SetEnvironmentVariableA("WAW_ENABLE_FUCK_RE","1");
    assert(handshake(&handshake_data)==S_OK);
    handshake_data.hooks=3;assert(handshake(&handshake_data)==S_FALSE);
    SetEnvironmentVariableA("WAW_ENABLE_FUCK_RE",nullptr);
    if(argc==3 && !std::strcmp(argv[2],"--handshake-only")) {
        assert(FreeLibrary(dll));
        puts("PASS: Syringe handshake follows the opt-in environment flag");
        return 0;
    }
    for(uint32_t page=0x800000;page<0xc00000;page+=0x10000)
        assert(VirtualAlloc(reinterpret_cast<void*>(page),0x10000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
    assert(tracked("GGI") && tracked("UNCONFIGURED_TYPE"));
    unsigned char* object=static_cast<unsigned char*>(VirtualAlloc(nullptr,4096,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(object);
    auto address=static_cast<uint32_t>(reinterpret_cast<uintptr_t>(object));
    put(address,0x7eb058);put(address+0x10,1234);
    uint32_t* array=static_cast<uint32_t*>(VirtualAlloc(nullptr,4096,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));assert(array);array[0]=address;
    put(0xa83dec,static_cast<uint32_t>(reinterpret_cast<uintptr_t>(array)));put(0xa83df8,1);
    DeleteFileA("DEBUG.txt");
    for(unsigned frame=1;frame<=100;++frame) {
        put(address+0x9c,frame);put(address+0x2b4,frame<75?0:0x12345678);
        record(frame);record(frame);
    }
    assert(GetFileAttributesA("DEBUG.txt")==INVALID_FILE_ATTRIBUTES);
    mismatch(101,"synthetic-SYNC");
    HANDLE file=CreateFileA("DEBUG.txt",GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,0,nullptr);assert(file!=INVALID_HANDLE_VALUE);
    DWORD size=GetFileSize(file,nullptr);CloseHandle(file);assert(size>1000);
    mismatch(101,"duplicate");
    file=CreateFileA("DEBUG.txt",GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,0,nullptr);assert(GetFileSize(file,nullptr)==size);CloseHandle(file);
    struct Registers {uint32_t origin,flags,edi,esi,ebp,esp,ebx,edx,ecx,eax;};
    auto normal=reinterpret_cast<DWORD(__cdecl*)(Registers*)>(GetProcAddress(dll,"FuckRE_SyncMismatch_NoMpDebug"));
    auto mp=reinterpret_cast<DWORD(__cdecl*)(Registers*)>(GetProcAddress(dll,"FuckRE_SyncMismatch_MpDebug"));
    assert(normal && mp);
    unsigned char event[14]={28,1,3,0x17,0xca,0,0,0x3e,0x86,0x41,0xc0,0x7d,5,15};
    Registers regs={};regs.ecx=static_cast<uint32_t>(reinterpret_cast<uintptr_t>(event));
    Registers saved=regs;put(0xa8ed84,102);assert(normal(&regs)==0);assert(!std::memcmp(&regs,&saved,sizeof(regs)));
    regs.edx=regs.ecx;regs.ecx=7;event[2]=255;saved=regs;
    // MPDEBUG selects an older slot independently of today's frame. Populate
    // a unit at the data pointer to check both the slot header and its body.
    const uint32_t slot=0xac6660+7*0x33c,body=0x810800;
    put(slot,0x12345678);put(slot+4,0xfffffffeu);put(slot+8,7);
    put(slot+0x2f4,1);put(slot+0x300,body);
    put(slot+0x334,body);put(slot+0x338,0x100);
    put(0xa8ed84,103);assert(mp(&regs)==0);assert(!std::memcmp(&regs,&saved,sizeof(regs)));
    regs.ecx=1;saved=regs;
    put(0xa8ed84,104);assert(normal(&regs)==0);assert(!std::memcmp(&regs,&saved,sizeof(regs)));
    assert(FreeLibrary(dll));
    puts("PASS: load, all types, 100 frames, no per-frame disk I/O, mismatch dump, dedup, both hook event arguments, unchanged registers, unload");
}
