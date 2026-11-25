#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include "Fuck_RE.h"
#include "HistoryRing.h"
#include "ReadableHistory.h"
#include "SyncEvent.h"
namespace {
fuckre::HistoryRing history;
unsigned last_dump=~0u, capture_errors=0, skipped_frames=0;
char root[MAX_PATH];
}
void FuckRE_CommitFrame(unsigned frame,const fuckre::Bytes& bytes,unsigned issues) {
    history.push(frame,bytes,issues);
}
bool FuckRE_HasFrame(unsigned frame) {
    return !history.frames().empty() && history.frames().back().number==frame;
}
void FuckRE_CaptureFrame(unsigned frame);
FUCK_RE_EXPORT void __cdecl FuckRE_RecordFrame(unsigned frame) {
    if(FuckRE_HasFrame(frame)) return;
    try {FuckRE_CaptureFrame(frame);} catch(...) {++capture_errors;++skipped_frames;}
}
static void dump(unsigned frame,const char* reason,bool manual,const fuckre::Bytes* event=nullptr) {
    if(!manual && last_dump==frame) return;
    char path[MAX_PATH];
    if(std::snprintf(path,sizeof(path),"%sDEBUG.txt",root)<0) return;
    FILE* f=std::fopen(path,"ab"); if(!f) return;
    const auto& frames=history.frames();
    std::fprintf(f,"\r\n[Fuck_RE] HISTORY_BEGIN schema=2 trigger=%u reason=%s frames=%zu first=%u last=%u budget=67108864 stored=%zu capture_errors=%u skipped_frames=%u scope=native43_plus_layers_raw phase=before-frame-increment\r\n",
        frame,reason,frames.size(),frames.empty()?0:frames.front().number,frames.empty()?0:frames.back().number,history.storage_bytes(),capture_errors,skipped_frames);
    std::fprintf(f,"[Fuck_RE] exe_sha256=6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5 codec=xor-runs-v1 identity=address+UniqueID-local raw_contains_pointers=1 window_target=64 keyframe_interval=16\r\n");
    if(event && event->size()==14)fuckre::SyncEvent::parse(*event).write(f);
    else std::fprintf(f,"[Fuck_RE] OffendingEvent status=%s\r\n",manual?"not_applicable":event?"unreadable":"not_supplied");
    std::fprintf(f,"[Fuck_RE] coverage evicted=%llu rejected=%llu trigger_frame_captured=%u\r\n",
        static_cast<unsigned long long>(history.evicted()),static_cast<unsigned long long>(history.rejected()),FuckRE_HasFrame(frame)?1:0);
    size_t consecutive=0,complete=0;
    unsigned expected=frames.empty()?0:frames.back().number;
    for(auto it=frames.rbegin();it!=frames.rend() && it->number==expected;++it,--expected) {
        ++consecutive;
        if(it->issues || complete+1!=consecutive)continue;
        ++complete;
    }
    std::fprintf(f,"[Fuck_RE] retention minimum=30 consecutive=%zu complete_consecutive=%zu byte_budget=soft depth_ok=%u capture_complete=%u\r\n",
        consecutive,complete,consecutive>=30?1:0,complete>=30?1:0);
    fuckre::ReadableHistory readable;
    fuckre::Bytes decoded;
    for(const auto& item:frames) {
        std::fprintf(f,"[Fuck_RE] FRAME number=%u key=%u raw=%zu packed=%zu issues=%u\r\n",item.number,item.keyframe?1:0,item.raw_size,item.packed.size(),item.issues);
        static const char digits[]="0123456789abcdef"; char hex[8193];
        for(size_t at=0;at<item.packed.size();at+=4096) {
            size_t n=std::min(size_t(4096),item.packed.size()-at);
            for(size_t i=0;i<n;++i) {unsigned b=item.packed[at+i];hex[i*2]=digits[b>>4];hex[i*2+1]=digits[b&15];}
            hex[n*2]=0;std::fprintf(f,"[Fuck_RE] DATA %s\r\n",hex);
        }
        try {
            decoded=fuckre::decode(item.packed,item.keyframe?fuckre::Bytes{}:decoded,item.raw_size);
            readable.write(f,decoded,item.issues);
        } catch(const std::exception& e) {
            std::fprintf(f,"[Fuck_RE] READABLE_ERROR frame=%u message=%s\r\n",item.number,e.what());
        }
    }
    std::fprintf(f,"[Fuck_RE] HISTORY_END trigger=%u\r\n",frame);
    bool ok=!std::ferror(f); if(std::fclose(f)!=0) ok=false;
    if(ok && !manual) last_dump=frame;
}
FUCK_RE_EXPORT void __cdecl FuckRE_ReportMismatch(unsigned frame,const char* reason) {
    // Keep one sampling phase across clients. The trigger can precede this
    // frame's increment; never label a mid-frame capture as a frame end.
    try {dump(frame,reason?reason:"SYNC",false);} catch(...) {++capture_errors;}
}
void FuckRE_ReportMismatchEvent(unsigned frame,const char* reason,const fuckre::Bytes& event) {
    try {dump(frame,reason,false,&event);} catch(...) {++capture_errors;}
}
FUCK_RE_EXPORT void __cdecl FuckRE_DumpHotkey(unsigned frame) {
    try {dump(frame,"manual-Ctrl+L",true);} catch(...) {++capture_errors;}
}
// Legacy ABI retained; history acquisition is now exclusively whole-frame based.
FUCK_RE_EXPORT int __cdecl FuckRE_IsTrackedType(const char* type) {return type && *type;}
FUCK_RE_EXPORT int __cdecl FuckRE_ShouldRecordSnapshot(unsigned,const char*) {return 1;}
FUCK_RE_EXPORT void __cdecl FuckRE_RecordSnapshot(const char*,unsigned,int,const char*,int,const char*,const char*,int,int,int,unsigned,int,const char*,const char*,const char*,const char*,unsigned) {}
FUCK_RE_EXPORT void __cdecl FuckRE_RecordRelation(const char*,unsigned,int,unsigned,int,const char*,const char*,unsigned) {}
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID) {
    if(reason==DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(module);
        if(!GetModuleFileNameA(nullptr,root,MAX_PATH)) root[0]=0;
        char* slash=std::strrchr(root,92); if(slash) slash[1]=0; else root[0]=0;
    }
    return TRUE;
}
