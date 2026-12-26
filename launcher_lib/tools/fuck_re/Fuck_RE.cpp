#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <memory>
#include "Fuck_RE.h"
#include "HistoryRing.h"
#include "ArchiveWriter.h"
#include "SyncEvent.h"
namespace {
fuckre::HistoryRing& history_state() {
    static fuckre::HistoryRing history;
    return history;
}
unsigned last_dump=~0u, capture_errors=0, skipped_frames=0;
// Keep all clients on the same sampling phase. SYNC and Ctrl+L bypass this gate.
constexpr unsigned capture_stride=16;
char root[MAX_PATH];
}
bool FuckRE_HasFrame(unsigned frame) {
    auto& history=history_state();
    return !history.frames().empty() && history.frames().back().number==frame;
}
void FuckRE_CaptureFrame(unsigned frame,unsigned& issues,fuckre::Bytes& out,unsigned slot=~0u);
FUCK_RE_EXPORT void __cdecl FuckRE_RecordFrame(unsigned frame) {
    if(frame%capture_stride!=0) return;
    if(FuckRE_HasFrame(frame)) return;
    auto& history=history_state();
    static const LONGLONG frequency=[] {
        LARGE_INTEGER value={};QueryPerformanceFrequency(&value);return value.QuadPart;
    }();
    LARGE_INTEGER start={},read_end={},end={};
    QueryPerformanceCounter(&start);
    try {
        unsigned issues=0;
        static fuckre::Bytes scratch;
        FuckRE_CaptureFrame(frame,issues,scratch);
        QueryPerformanceCounter(&read_end);
        if(!history.frames().empty() && frame<history.frames().back().number)last_dump=~0u;
        scratch=history.push(frame,std::move(scratch),issues);
        if(frequency && QueryPerformanceCounter(&end))
            history.set_capture_time(frame,uint32_t((end.QuadPart-start.QuadPart)*1000000/frequency),
                uint32_t((read_end.QuadPart-start.QuadPart)*1000000/frequency));
    } catch(...) {++capture_errors;++skipped_frames;}
}
static void dump(unsigned frame,const char* reason,bool manual,const fuckre::Bytes* event=nullptr,unsigned slot=~0u) {
    auto& history=history_state();
    if(!manual && last_dump==frame) return;
    // Take the trigger image before formatting history or performing file I/O.
    fuckre::Bytes trigger_raw;
    unsigned trigger_issues=0;
    try {FuckRE_CaptureFrame(frame,trigger_issues,trigger_raw,slot);}
    catch(...) {trigger_raw.clear();++capture_errors;}
    std::unique_ptr<fuckre::Frame> trigger;
    try {
        if(!trigger_raw.empty())trigger=std::make_unique<fuckre::Frame>(history.snapshot(frame,trigger_raw,trigger_issues));
    } catch(...) {++capture_errors;}
    char path[MAX_PATH];
    if(std::snprintf(path,sizeof(path),"%sDEBUG.txt",root)<0) return;
    FILE* f=std::fopen(path,"ab"); if(!f) return;
    std::unique_ptr<FILE,decltype(&std::fclose)> output(f,&std::fclose);
    std::setvbuf(f,nullptr,_IOFBF,256*1024);
    const auto& frames=history.frames();
    std::fprintf(f,"\r\n[Fuck_RE] HISTORY_BEGIN schema=3 trigger=%u reason=%s frames=%zu first=%u last=%u budget=67108864 stored=%zu capture_errors=%u skipped_frames=%u scope=native43_plus_layers_raw phase=before-frame-increment\r\n",
        frame,reason,frames.size(),frames.empty()?0:frames.front().number,frames.empty()?0:frames.back().number,history.storage_bytes(),capture_errors,skipped_frames);
    std::fprintf(f,"[Fuck_RE] layout_reference_exe_sha256=6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5 codec=lz4-base-xor-v1 identity=address+UniqueID-local raw_contains_pointers=1 window_target=64 keyframe=shared\r\n");
    if(event && event->size()==14)fuckre::SyncEvent::parse(*event).write(f);
    else std::fprintf(f,"[Fuck_RE] OffendingEvent status=%s\r\n",manual?"not_applicable":event?"unreadable":"not_supplied");
    if(event && event->size()==14) {
        std::fprintf(f,"[Fuck_RE] event_raw=");
        for(auto b:*event)std::fprintf(f,"%02x",unsigned(b));
        std::fprintf(f,"\r\n");
    }
    std::fprintf(f,"[Fuck_RE] coverage evicted=%llu rejected=%llu trigger_frame_captured=%u\r\n",
        static_cast<unsigned long long>(history.evicted()),static_cast<unsigned long long>(history.rejected()),trigger?1:0);
    size_t complete_samples=0;
    for(auto it=frames.rbegin();it!=frames.rend() && !it->issues;++it)++complete_samples;
    const size_t frame_span=frames.empty()?0:size_t(frames.back().number-frames.front().number+1);
    std::fprintf(f,"[Fuck_RE] retention minimum=30 sampling_stride=%u samples=%zu complete_samples=%zu frame_span=%zu byte_budget=soft depth_ok=%u capture_complete=%u\r\n",
        capture_stride,frames.size(),complete_samples,frame_span,frames.size()>=30?1:0,complete_samples>=30?1:0);
    fuckre::ArchiveWriter archive(f);
    for(const auto& item:frames)archive.write(item,false);
    if(trigger)archive.write(*trigger,true);
    else std::fprintf(f,"[Fuck_RE] TRIGGER_ERROR unavailable\r\n");
    std::fprintf(f,"[Fuck_RE] HISTORY_END trigger=%u\r\n",frame);
    bool ok=!std::ferror(f); if(std::fclose(output.release())!=0) ok=false;
    if(ok && !manual) last_dump=frame;
}
FUCK_RE_EXPORT void __cdecl FuckRE_ReportMismatch(unsigned frame,const char* reason) {
    // Keep one sampling phase across clients. The trigger can precede this
    // frame's increment; never label a mid-frame capture as a frame end.
    try {dump(frame,reason?reason:"SYNC",false);} catch(...) {++capture_errors;}
}
void FuckRE_ReportMismatchEvent(unsigned frame,const char* reason,const fuckre::Bytes& event,unsigned slot) {
    try {dump(frame,reason,false,&event,slot);} catch(...) {++capture_errors;}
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
