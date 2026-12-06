// Read-only snapshot adapter. No game virtual functions, RNG calls or report calls.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdint>
#include <cstring>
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
#include "NativeMpDebug.h"
#ifdef _MSC_VER
#include <intrin.h>
#else
#include <cpuid.h>
#endif
struct Group {const char* name; uint32_t vector;};
struct TypeInfo {uint32_t vtable,rtti,size;};
#include "Layout.generated.h"
void FuckRE_ReportMismatchEvent(unsigned,const char*,const fuckre::Bytes&,unsigned);
namespace {
bool read_memory(uint32_t address,void* output,size_t size) {
    SIZE_T done=0;
    return address && ReadProcessMemory(GetCurrentProcess(),reinterpret_cast<void*>(address),output,size,&done) && done==size;
}
// Nearby getter slots, code signatures and small fields share pages. Cache
// them only during a single simulation-thread callback. Events and frames
// never reuse another callback's memory image.
class FrameReader {
    static constexpr uint32_t block_size=16384;
    struct Page {uint32_t tag=0xffffffffu;unsigned char bytes[block_size];};
    std::vector<Page> pages_{256};
    // The simulation thread owns the category arrays and their members for
    // this callback. Group adjacent members by committed readable region.
    // External references and anything outside that region use checked reads.
    struct Region {uint32_t start=0;uint64_t end=0;};
    std::vector<Region> owned_{65536};
public:
    void begin(){
        for(auto& page:pages_)page.tag=0xffffffffu;
        std::fill(owned_.begin(),owned_.end(),Region{});
    }
    const unsigned char* member(uint32_t address,size_t count) {
        if(!address || !count)return nullptr;
        auto range=owned_[address>>16];
        uint64_t end=uint64_t(address)+count;
        const auto* ptr=reinterpret_cast<const unsigned char*>(address);
        if(range.start<=address && end<=range.end)return ptr;
        MEMORY_BASIC_INFORMATION info={};
        if(!VirtualQuery(ptr,&info,sizeof(info)) || info.State!=MEM_COMMIT ||
           (info.Protect&(PAGE_GUARD|PAGE_NOACCESS)) ||
           !(info.Protect&(PAGE_READONLY|PAGE_READWRITE|PAGE_WRITECOPY|PAGE_EXECUTE_READ|PAGE_EXECUTE_READWRITE|PAGE_EXECUTE_WRITECOPY)))
            return nullptr;
        range.start=uint32_t(reinterpret_cast<uintptr_t>(info.BaseAddress));
        range.end=uint64_t(range.start)+info.RegionSize;
        if(end>range.end)return nullptr;
        for(uint64_t i=range.start>>16;i<=(range.end-1)>>16;++i)owned_[size_t(i)]=range;
        return ptr;
    }
    bool operator()(uint32_t address,void* out,size_t count){
        if(!address || !count)return false;
        uint32_t base=address&~(block_size-1);
        if(count>block_size-(address-base))return read_memory(address,out,count);
        auto& page=pages_[(base/block_size)%pages_.size()];
        if(page.tag!=base){
            page.tag=0xffffffffu;
            if(!read_memory(base,page.bytes,sizeof(page.bytes)))return read_memory(address,out,count);
            page.tag=base;
        }
        std::memcpy(out,page.bytes+address-base,count);return true;
    }
};
uint32_t word(uint32_t address) {uint32_t value=0;read_memory(address,&value,4);return value;}
// One reusable open-addressed set avoids allocating a node for each of the
// thousands of rule definitions observed again on every frame.
class SeenAddresses {
    std::vector<uint32_t> slots_=std::vector<uint32_t>(32768);
    size_t used_=0;
public:
    void clear(){std::fill(slots_.begin(),slots_.end(),0);used_=0;}
    bool insert(uint32_t address){
        if(used_*2>=slots_.size()){
            auto old=std::move(slots_);
            slots_.assign(old.size()*2,0);used_=0;
            for(auto value:old)if(value)insert(value);
        }
        auto mask=slots_.size()-1;
        size_t i=((address^(address>>16))*0x9e3779b1u>>3)&mask;
        while(slots_[i]){
            if(slots_[i]==address)return false;
            i=(i+1)&mask;
        }
        slots_[i]=address;++used_;return true;
    }
};
const TypeInfo* info(uint32_t vt) {
    auto end=std::end(types);
    auto it=std::lower_bound(std::begin(types),end,vt,[](const TypeInfo& t,uint32_t key){return t.vtable<key;});
    return it!=end && it->vtable==vt?it:nullptr;
}
struct Registers {uint32_t origin,flags,edi,esi,ebp,esp,ebx,edx,ecx,eax;};
struct Handshake {int size,hooks;uint32_t checksum,exe_size,timestamp,crc;int capacity;char* message;};
struct alignas(16) Hook {uint32_t address,size;const char* name;uint32_t reserved;};
}
void FuckRE_CaptureFrame(unsigned frame,unsigned& issues,fuckre::Bytes& out,unsigned slot) {
    // Stream: magic, frame, crc, scenario RNG raw state, groups; every group
    // stores ordered membership and each object body once, preserving pointers.
    static FrameReader cache;
    cache.begin();
    auto read=[&](uint32_t a,void* p,size_t n){return cache(a,p,n);};
    static size_t last_size=4*1024*1024;
    out.clear();
    if(out.capacity()<last_size)out.reserve(last_size+last_size/16);
    auto put=[&](uint32_t n){fuckre::put32(out,n);};
    put(0x32485246);put(frame);put(word(0xac51fc));
    const uint32_t scenario=word(0xa8b230);
    issues=0;
    fuckre::Bytes rng(1012,0);
    if(!scenario || !read(scenario+0x218,rng.data(),rng.size())) ++issues;
    put(static_cast<uint32_t>(rng.size()));out.insert(out.end(),rng.begin(),rng.end());
    put(sizeof(groups)/sizeof(groups[0]));
    static SeenAddresses captured;
    captured.clear();
    fuckre::Bytes motion;uint32_t motion_count=0;
    std::map<uint32_t,fuckre::Bytes> external;
    std::map<uint32_t,uint32_t> references;
    std::set<uint32_t> coord_targets;
    std::map<uint32_t,std::string> colors;
    auto read_word=[&](uint32_t a,uint32_t& v){return read(a,&v,4);};
    // Use the game's x87 precision/rounding for Foot vector lengths. The
    // conversion helper uses a second control word at 0x822D80.
    uint16_t cw=0;
#ifdef _MSC_VER
    __asm fnstcw cw
#else
    asm volatile("fnstcw %0" : "=m"(cw));
#endif
    uint32_t convert_cw=0;
    if(!read(0x822d80,&convert_cw,4)){++issues;convert_cw=0xffffffffu;}
    auto capture_lookup=[&](uint32_t a,uint32_t& v){
        auto it=external.find(a);
        if(it!=external.end()){size_t at=0;v=fuckre::get32(it->second,at);return true;}
        if(!read(a,&v,4))return false;
        fuckre::put32(external[a],v);return true;
    };
    fuckre::Bytes data,pointers;
    for(auto g:capture_order) {
        put(g);
        uint32_t vector[6]={};
        if(!read(groups[g].vector,vector,sizeof(vector)) || vector[4]>100000 || (vector[4] && !vector[1])) {
            put(0);++issues;continue;
        }
        put(vector[4]);
        pointers.resize(vector[4]*4);
        if(!pointers.empty() && !read(vector[1],pointers.data(),pointers.size())) {
            std::fill(pointers.begin(),pointers.end(),0);
            ++issues;
        }
        for(uint32_t i=0;i<vector[4];++i) {
            uint32_t address=0;std::memcpy(&address,pointers.data()+i*4,4);
            put(address);
            if(!address || !captured.insert(address)) {put(0);continue;}
            uint32_t vtable=0;
            const auto* header=cache.member(address,sizeof(vtable));
            if(header)std::memcpy(&vtable,header,sizeof(vtable));
            else read_word(address,vtable);
            const TypeInfo* t=info(vtable);
            // Modded vtables are not trusted for Size() calls. Preserve the
            // base identity and mark coverage incomplete instead of guessing.
            const unsigned size=t?t->size:0x24;
            if(!t) ++issues;
            const auto* body=t?cache.member(address,size):nullptr;
            if(body) {
                put(size);out.insert(out.end(),body,body+size);
                // Most rule definitions have no pointers to archive. Their
                // entire original byte image is already present in this frame.
                static const auto needs_detail=[] {
                    std::array<bool,74> required{};
                    for(unsigned id:{1,2,6,13,15,16})required[id]=true;
                    for(unsigned id=0;id<required.size();++id){
                        auto recipe=fuckre::report_crc::recipe(id);
                        if(!recipe)continue;
                        if(recipe->base==fuckre::report_crc::Base::Object)required[id]=true;
                        for(auto& f:recipe->fields)
                            if(f.kind>=fuckre::report_crc::Kind::Reference)required[id]=true;
                    }
                    return required;
                }();
                if(!needs_detail[t->rtti])continue;
                data.assign(body,body+size);
            } else {
                data.resize(size);
                if(!read(address,data.data(),data.size())) {put(0xffffffff);++issues;continue;}
                put(size);out.insert(out.end(),data.begin(),data.end());
            }
            if(t && t->rtti==13) {
                size_t at=0x16054;
                uint32_t index=fuckre::get32(data,at),array=0,scheme=0,id=0;
                std::string color;
                if(index<65536 && read_word(0xb054d4,array) && array && read_word(array+4*index,scheme) && scheme &&
                   read_word(scheme+0x304,id) && id) {
                    for(unsigned i=0;i<256;++i){
                        char ch;
                        if(!read(id+i,&ch,1)){color.clear();break;}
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
                        if(!read(a,bytes.data(),n))return nullptr;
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
                        if(read(pointer,buffer.data(),buffer.size()))sequence=std::move(buffer);
                        else ++issues;
                    }
                }
            }
            if(t && (t->rtti==1||t->rtti==2||t->rtti==6||t->rtti==15)) {
                if(!fuckre::capture_techno_arrays(data,read,external))++issues;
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
                    if(cw!=convert_cw && !fuckre::native_foot_length(int16_t(xy),int16_t(xy>>16),0,convert_cw,convert_cw,capture_lookup,value))++issues;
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
                if(read_word(address+0x674,loco)&&loco&&read_word(loco,vt)) {
                    for(unsigned k=0;k<3;++k) {
                        uint32_t method=0;
                        unsigned char code[10]={};
                        if(read_word(vt+0xbc+4*k,method)&&read(method,code,sizeof(code))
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
        uint32_t value=0;if(!read(address,&value,4))++issues;put(value);
    }
    uint32_t crc_history[256]={};
    if(!read(0xb04474,crc_history,sizeof(crc_history)))++issues;
    for(auto value:crc_history)put(value);
    uint32_t session_type=0;
    if(!read(0xa8b238,&session_type,4))++issues;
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
        const auto identity=fuckre::capture_reference_identity(address,read);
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
    bool net_ok=fuckre::local_addresses(read,ips);
    if(!net_ok)++issues;
    put(net_ok);put(uint32_t(ips.size()));for(auto ip:ips)put(ip);
    unsigned char peers[8*0x68]={};
    if(!read(0xa8b574,peers,sizeof(peers)))++issues;
    out.insert(out.end(),peers,peers+sizeof(peers));
    // Both EXE version functions return pointers to these fixed strings.
    for(auto addr:{0xba4201u,0xba4231u,0x822d20u}){
        char name[48]={};
        if(!read(addr,name,sizeof(name)))++issues;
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
    if(!fuckre::archive_mp_slot(frame,slot,read,out))++issues;
    last_size=out.size();
}
extern "C" __declspec(dllexport) HRESULT __cdecl SyringeHandshake(Handshake* h) {
    if(!h || h->size<int(sizeof(Handshake))) return E_INVALIDARG;
    char enabled[8]={};
    if(GetEnvironmentVariableA("WAW_ENABLE_FUCK_RE",enabled,sizeof(enabled)) && enabled[0]!='1')
        return S_FALSE;
    return h->hooks==4 ? S_OK:S_FALSE;
}
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_MainLoopAfterRender(Registers*) {
    unsigned frame=word(0xa8ed84);
    static bool previous=false;
    bool down=(GetAsyncKeyState(VK_CONTROL)&0x8000) && (GetAsyncKeyState('L')&0x8000);
    if(down && !previous) FuckRE_DumpHotkey(frame);
    previous=down;return 0;
}
// Replay CMP before the frame store: Syringe tests the hook return value
// after restoring EFLAGS, and the following JE needs the game comparison.
// At this instruction EDX holds the next frame number and the global still
// holds the completed frame. Every advancing iteration executes this store.
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_FrameAdvance(Registers*) {
    FuckRE_RecordFrame(word(0xa8ed84));return 0;
}
static void mismatch_with_event(const char* reason,uint32_t address,unsigned slot=~0u) {
    fuckre::Bytes event(14);
    if(!read_memory(address,event.data(),event.size()))event.clear();
    FuckRE_ReportMismatchEvent(word(0xa8ed84),reason,event,slot);
}
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_SyncMismatch_NoMpDebug(Registers* regs) {
    // ECX saved at 0x64DEB2 and later printed at 0x64F250.
    mismatch_with_event("SYNC-NOMPDEBUG",regs?regs->ecx:0);
    return 0; // Syringe relocates prologue; preserve the original report writer.
}
extern "C" __declspec(dllexport) DWORD __cdecl FuckRE_SyncMismatch_MpDebug(Registers* regs) {
    // EDX saved at 0x651701, reloaded at 0x651FD0 for event printing.
    // ECX selects one of 256 native history slots.
    mismatch_with_event("SYNC-MPDEBUG",regs?regs->edx:0,regs?regs->ecx:~0u);return 0;
}
#ifdef __GNUC__
#define HOOK_SECTION __attribute__((section(".syhks00"),used))
#define HOOK_EXPORT
#else
#pragma section(".syhks00",read,write)
#define HOOK_SECTION __declspec(allocate(".syhks00"))
#define HOOK_EXPORT __declspec(dllexport)
#endif
// Syringe reads this table directly from the PE section. Exporting the table
// keeps MSVC's /OPT:REF from discarding this otherwise unreferenced data.
HOOK_SECTION HOOK_EXPORT Hook hooks[]={
    {0x55de7f,8,"FuckRE_FrameAdvance",0},
    {0x55ddaa,5,"FuckRE_MainLoopAfterRender",0},
    {0x64dea0,6,"FuckRE_SyncMismatch_NoMpDebug",0},
    {0x6516f0,6,"FuckRE_SyncMismatch_MpDebug",0}
};
