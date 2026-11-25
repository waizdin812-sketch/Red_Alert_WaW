// Read-only snapshot adapter. No game virtual functions, RNG calls or report calls.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
#include <unordered_set>
#include <set>
#include "Fuck_RE.h"
#include "HistoryRing.h"
#include "NativeLocomotor.h"
#include "ExternalState.h"
#include "NativeFootLength.h"
#include "NativeReportChecksum.h"
#ifdef _MSC_VER
#include <float.h>
#endif
#include "ReferenceIdentity.h"
#include "NativeCoordinates.h"
#include "NativeNetwork.h"
#ifdef _MSC_VER
#include <intrin.h>
#else
#include <cpuid.h>
#endif
struct Group {const char* name; uint32_t vector;};
struct TypeInfo {uint32_t vtable,rtti,size;};
#include "Layout.generated.h"
void FuckRE_CommitFrame(unsigned,const fuckre::Bytes&,unsigned);
void FuckRE_ReportMismatchEvent(unsigned,const char*,const fuckre::Bytes&);
namespace {
bool read_memory(uint32_t address,void* output,size_t size) {
    SIZE_T done=0;
    return address && ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(address),output,size,&done) && done==size;
}
uint32_t word(uint32_t address) {uint32_t value=0;read_memory(address,&value,4);return value;}
const TypeInfo* info(uint32_t vt) {
    for(const auto& t:types) if(t.vtable==vt) return &t;
    return nullptr;
}
struct Registers {uint32_t origin,flags,edi,esi,ebp,esp,ebx,edx,ecx,eax;};
struct Handshake {int size,hooks;uint32_t checksum,exe_size,timestamp,crc;int capacity;char* message;};
struct alignas(16) Hook {uint32_t address,size;const char* name;uint32_t reserved;};
}
void FuckRE_CaptureFrame(unsigned frame) {
    // Stream: magic, frame, crc, scenario RNG raw state, groups; every group
    // stores ordered membership and each object body once, preserving pointers.
    fuckre::Bytes out;out.reserve(4*1024*1024);
    auto put=[&](uint32_t n){fuckre::put32(out,n);};
    put(0x32485246);put(frame);put(word(0xac51fc));
    const uint32_t scenario=word(0xa8b230);
    unsigned issues=0;
    fuckre::Bytes rng(1012,0);
    if(!scenario || !read_memory(scenario+0x218,rng.data(),rng.size())) ++issues;
    put(static_cast<uint32_t>(rng.size()));out.insert(out.end(),rng.begin(),rng.end());
    put(sizeof(groups)/sizeof(groups[0]));
    std::unordered_set<uint32_t> captured;captured.reserve(16384);
    fuckre::Bytes motion;uint32_t motion_count=0;
    std::map<uint32_t,fuckre::Bytes> external;
    std::map<uint32_t,uint32_t> references;
    std::set<uint32_t> coord_targets;
    std::map<uint32_t,std::string> colors;
    auto read_word=[](uint32_t a,uint32_t& v){return read_memory(a,&v,4);};
    // Use the game's x87 precision/rounding for Foot vector lengths. The
    // conversion helper uses a second control word at 0x822D80.
    uint16_t cw=0;
#ifdef _MSC_VER
    __asm fnstcw cw
#else
    asm volatile("fnstcw %0" : "=m"(cw));
#endif
    uint32_t convert_cw=0;
    if(!read_memory(0x822d80,&convert_cw,4)){++issues;convert_cw=0xffffffffu;}
    auto capture_lookup=[&](uint32_t a,uint32_t& v){
        auto it=external.find(a);
        if(it!=external.end()){size_t at=0;v=fuckre::get32(it->second,at);return true;}
        if(!read_memory(a,&v,4))return false;
        fuckre::put32(external[a],v);return true;
    };
    for(uint32_t g=0;g<sizeof(groups)/sizeof(groups[0]);++g) {
        put(g);
        uint32_t vector[6]={};
        if(!read_memory(groups[g].vector,vector,sizeof(vector)) || vector[4]>100000 || (vector[4] && !vector[1])) {
            put(0);++issues;continue;
        }
        put(vector[4]);
        fuckre::Bytes pointers(vector[4]*4);
        if(!pointers.empty() && !read_memory(vector[1],pointers.data(),pointers.size())) {++issues;}
        for(uint32_t i=0;i<vector[4];++i) {
            uint32_t address=0;std::memcpy(&address,pointers.data()+i*4,4);
            put(address);
            if(!address || !captured.insert(address).second) {put(0);continue;}
            const TypeInfo* t=info(word(address));
            // Modded vtables are not trusted for Size() calls. Preserve the
            // base identity and mark coverage incomplete instead of guessing.
            const unsigned size=t?t->size:0x24;
            if(!t) ++issues;
            // Bound per-frame memory, report incomplete frames explicitly.
            if(out.size()+size>32*1024*1024) {put(0xfffffffe);++issues;continue;}
            fuckre::Bytes data(size);
            if(!read_memory(address,data.data(),data.size())) {put(0xffffffff);++issues;continue;}
            put(size);out.insert(out.end(),data.begin(),data.end());
            if(t && t->rtti==13) {
                size_t at=0x16054;
                uint32_t index=fuckre::get32(data,at),array=0,scheme=0,id=0;
                std::string color;
                if(index<65536 && read_word(0xb054d4,array) && array && read_word(array+4*index,scheme) && scheme &&
                   read_word(scheme+0x304,id) && id) {
                    for(unsigned i=0;i<256;++i){
                        char ch;
                        if(!read_memory(id+i,&ch,1)){color.clear();break;}
                        if(!ch)break;
                        if(i==255){color.clear();break;}
                        color+=ch;
                    }
                }
                if(color.empty())++issues;
                colors[address]=std::move(color);
            }
            if(const auto* recipe=t?fuckre::report_crc::recipe(t->rtti):nullptr) {
                auto block=[&](uint32_t a,size_t n)->const fuckre::Bytes*{
                    auto& saved=external[a];
                    if(saved.size()<n){
                        fuckre::Bytes bytes(n);
                        if(!read_memory(a,bytes.data(),n))return nullptr;
                        saved=std::move(bytes);
                    }
                    return &saved;
                };
                auto ref=[&](uint32_t a,uint32_t mask){if(a)references[a]|=mask;};
                if(!fuckre::report_crc::dependencies(*recipe,data,ref,block))++issues;
            }
            // InfantryType 0x524872 hashes a pointed-to infantry sequence table.
            if(t && t->rtti==16) {
                size_t at=0xe3c;
                uint32_t pointer=fuckre::get32(data,at);
                if(pointer) {
                    auto& sequence=external[pointer];
                    if(sequence.size()<1512) {
                        fuckre::Bytes buffer(1512);
                        if(read_memory(pointer,buffer.data(),buffer.size()))sequence=std::move(buffer);
                        else ++issues;
                    }
                }
            }
            if(t && (t->rtti==1||t->rtti==2||t->rtti==6||t->rtti==15)) {
                if(!fuckre::capture_techno_arrays(data,read_memory,external))++issues;
                auto field=[&](size_t offset){return fuckre::get32(data,offset);};
                coord_targets.insert(field(0x2b4));
                if(t->rtti!=6)coord_targets.insert(field(0x5a4));
                else coord_targets.insert(address);
                auto add_ref=[&](uint32_t target,uint32_t mask){if(target)references[target]|=mask;};
                for(size_t offset:{0x30,0x34})add_ref(field(offset),1);
                for(auto pair:{std::pair<size_t,size_t>{0xe4,0xe8},{0x45c,0x468},{0x474,0x480}}) {
                    auto array=external.find(field(pair.first));
                    if(array==external.end())continue;
                    int32_t count=int32_t(field(pair.second));
                    for(size_t at=0;count>0 && at/4<uint32_t(count) && at+4<=array->second.size();) {
                        auto target=fuckre::get32(array->second,at);
                        if(!target && pair.first!=0xe4)++issues;
                        add_ref(target,pair.first==0xe4?3:1);
                    }
                }
                if(t->rtti==6) {
                    for(size_t offset:{0x540,0x548})add_ref(field(offset),1);
                } else {
                    for(size_t offset:{0x5a4,0x5a8,0x5d4,0x5d8})add_ref(field(offset),1);
                    uint32_t xy=field(0x558),value=0;
                    if(!fuckre::native_foot_length(int16_t(xy),int16_t(xy>>16),0,cw,convert_cw,capture_lookup,value))++issues;
                    for(size_t at:{0x568,0x678})
                        if(!fuckre::native_foot_length(int32_t(field(at)),int32_t(field(at+4)),int32_t(field(at+8)),convert_cw,convert_cw,capture_lookup,value))++issues;
                    if(t->rtti==1) {
                        if(!field(0x6c4))++issues;
                        add_ref(field(0x6c4),3);add_ref(field(0x6c8),1);
                    }
                }
            }
            if(t && t->rtti==1) {
                uint32_t loco=0,vt=0,values[3]={},valid=0;
                auto read_word=[&](uint32_t a,uint32_t& v){return read_memory(a,&v,4);};
                if(read_word(address+0x674,loco)&&loco&&read_word(loco,vt)) {
                    for(unsigned k=0;k<3;++k) {
                        uint32_t method=0;
                        unsigned char code[10]={};
                        if(read_word(vt+0xbc+4*k,method)&&read_memory(method,code,sizeof(code))
                            &&fuckre::locomotor_code_matches(method,code)
                            &&fuckre::locomotor_value(method,loco,read_word,values[k]))valid|=1u<<k;
                    }
                }
                if(valid!=7)++issues;
                for(uint32_t v:{address,loco,valid,values[0],values[1],values[2]})fuckre::put32(motion,v);
                ++motion_count;
            }
        }
    }
    // Native report 0x64E013..0x64E1FC. Archive values rather than calling
    // the report (which advances RNG and writes global accumulators).
    put(0x33585445);put(1);put(265*4);
    for(uint32_t address:{0xabcd48u,0xabcd4cu,0xa8b568u,0xa8db9cu,0xa8eb60u,0xa8b554u}) {
        uint32_t value=0;if(!read_memory(address,&value,4))++issues;put(value);
    }
    uint32_t crc_history[256]={};
    if(!read_memory(0xb04474,crc_history,sizeof(crc_history)))++issues;
    for(auto value:crc_history)put(value);
    uint32_t session_type=0;
    if(!read_memory(0xa8b238,&session_type,4))++issues;
    put(session_type);put(cw);put(convert_cw);
    put(0x33434f4c);put(motion_count);
    out.insert(out.end(),motion.begin(),motion.end());
    put(0x33545845);put(static_cast<uint32_t>(external.size()));
    for(const auto& block:external) {
        put(block.first);put(static_cast<uint32_t>(block.second.size()));
        out.insert(out.end(),block.second.begin(),block.second.end());
    }

    put(0x33464552);put(static_cast<uint32_t>(references.size()));
    for(const auto& ref:references) {
        uint32_t address=ref.first;
        const auto identity=fuckre::capture_reference_identity(address,read_memory);
        put(address);put(identity.valid);put(identity.uid);put(identity.rtti);
        if((identity.valid&ref.second)!=ref.second)++issues;
    }
    put(0x31504552);put(uint32_t(colors.size()));
    for(const auto& entry:colors){
        put(entry.first);put(uint32_t(entry.second.size()));
        out.insert(out.end(),entry.second.begin(),entry.second.end());
    }
    coord_targets.erase(0);put(uint32_t(coord_targets.size()));
    auto get_type=[](uint32_t vt,uint32_t& rtti){
        const auto* t=info(vt);if(!t)return false;rtti=t->rtti;return true;
    };
    for(uint32_t address:coord_targets){
        auto xy=fuckre::report_xy(address,read_word,get_type);
        put(address);put(xy.rtti);put(xy.x);put(xy.y);put(xy.valid);
        if(!xy.valid)++issues;
    }
    put(0x3154454e);
    std::vector<uint32_t> ips;
    bool net_ok=fuckre::local_addresses(read_memory,ips);
    if(!net_ok)++issues;
    put(net_ok);put(uint32_t(ips.size()));for(auto ip:ips)put(ip);
    unsigned char peers[8*0x68]={};
    if(!read_memory(0xa8b574,peers,sizeof(peers)))++issues;
    out.insert(out.end(),peers,peers+sizeof(peers));
    // Both EXE version functions return pointers to these fixed strings.
    for(auto addr:{0xba4201u,0xba4231u,0x822d20u}){
        char name[48]={};
        if(!read_memory(addr,name,sizeof(name)))++issues;
        out.insert(out.end(),name,name+sizeof(name));
    }
    for(uint32_t addr:{0x822d1cu,0x822d5cu,0x822d60u})put(word(addr));
#ifdef _MSC_VER
    int regs[4];
    __cpuid(regs,0);put(regs[1]);put(regs[3]);put(regs[2]);
    __cpuid(regs,1);put(regs[0]);put(regs[3]);
#else
    unsigned a,b,c,d;
    __cpuid(0,a,b,c,d);put(b);put(d);put(c);
    __cpuid(1,a,b,c,d);put(a);put(d);
#endif
    FuckRE_CommitFrame(frame,out,issues);
}
extern "C" __declspec(dllexport) HRESULT __cdecl SyringeHandshake(Handshake* h) {
    if(!h || h->size<int(sizeof(Handshake))) return E_INVALIDARG;
    return h->exe_size==6479872 && h->timestamp==1004491854 && h->crc==0x5e0bb5bf && h->hooks==4 ? S_OK:S_FALSE;
}
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_MainLoopAfterRender(Registers*) {
    unsigned frame=word(0xa8ed84);
    static bool previous=false;
    bool down=(GetAsyncKeyState(VK_CONTROL)&0x8000) && (GetAsyncKeyState('L')&0x8000);
    if(down && !previous) FuckRE_DumpHotkey(frame);
    previous=down;return 0;
}
// At this instruction EDX holds the next frame number and the global still
// holds the completed frame. Every advancing iteration executes this store.
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_FrameAdvance(Registers*) {
    FuckRE_RecordFrame(word(0xa8ed84));return 0;
}
static void mismatch_with_event(const char* reason,uint32_t address) {
    fuckre::Bytes event(14);
    if(!read_memory(address,event.data(),event.size()))event.clear();
    FuckRE_ReportMismatchEvent(word(0xa8ed84),reason,event);
}
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_SyncMismatch_NoMpDebug(Registers* regs) {
    // ECX saved at 0x64DEB2 and later printed at 0x64F250.
    mismatch_with_event("SYNC-NOMPDEBUG",regs?regs->ecx:0);
    return 0; // Syringe relocates prologue; preserve the original report writer.
}
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_SyncMismatch_MpDebug(Registers* regs) {
    // EDX saved at 0x651701, reloaded at 0x651FD0 for event printing.
    // ECX is the player index, not the event pointer.
    mismatch_with_event("SYNC-MPDEBUG",regs?regs->edx:0);return 0;
}
#ifdef __GNUC__
#define HOOK_SECTION __attribute__((section(".syhks00"),used))
#else
#pragma section(".syhks00",read,write)
#define HOOK_SECTION __declspec(allocate(".syhks00"))
#endif
HOOK_SECTION static Hook hooks[]={
    {0x55de81,6,"FuckRE_FrameAdvance",0},
    {0x55ddaa,5,"FuckRE_MainLoopAfterRender",0},
    {0x64dea0,6,"FuckRE_SyncMismatch_NoMpDebug",0},
    {0x6516f0,6,"FuckRE_SyncMismatch_MpDebug",0}
};
