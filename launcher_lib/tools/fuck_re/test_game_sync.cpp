// Disposable game fixture. Request the original SYNC at the end of frame 96
// and measure frame intervals beforehand. This module is never deployed.
#include <windows.h>
#include <algorithm>
#include <array>
#include <cstdint>
#include <cstdio>

extern "C" __declspec(dllexport) DWORD __cdecl CompareNativeSync(void*) {
    const auto frame=*reinterpret_cast<const uint32_t*>(0xa8ed84);
    static bool done=false;
    static bool checked_slot=false;
    if(!*reinterpret_cast<const uint32_t*>(0xa83d4c))return 0;
    if(done){
        if(!checked_slot && frame==97 && *reinterpret_cast<const unsigned char*>(0xb04880)){
            checked_slot=true;
            unsigned char event[14]={28};
            CopyMemory(event+3,&frame,4);
            auto report=reinterpret_cast<void(__fastcall*)(unsigned,const unsigned char*)>(0x6516f0);
            // The first report selects a slot different from the trigger
            // frame. The remaining files independently cover the full window.
            report(80,event);
            for(unsigned slot=32;slot<96;++slot)if(slot!=80)report(slot,event);
        }
        return 0;
    }
    static LARGE_INTEGER previous={};
    static std::array<LONGLONG,80> intervals={};
    static size_t samples=0;
    LARGE_INTEGER now={};
    QueryPerformanceCounter(&now);
    if(frame>=16 && previous.QuadPart && samples<intervals.size())
        intervals[samples++]=now.QuadPart-previous.QuadPart;
    previous=now;
    if(frame<96)return 0;
    done=true;
    LARGE_INTEGER frequency={};
    if(samples && QueryPerformanceFrequency(&frequency)){
        std::sort(intervals.begin(),intervals.begin()+samples);
        if(auto file=std::fopen("test-frame-time.txt","wb")){
            auto ms=[&](size_t n){return intervals[n]*1000000/frequency.QuadPart;};
            std::fprintf(file,"frame=%u samples=%zu median_us=%lld p95_us=%lld max_us=%lld\n",
                frame,samples,ms(samples/2),ms((samples*95+99)/100-1),ms(samples-1));
            std::fclose(file);
        }
    }
    unsigned char event[14]={28};
    CopyMemory(event+3,&frame,4);
    const auto report=reinterpret_cast<void(__fastcall*)(const unsigned char*)>(0x64dea0);
    report(event);
    return 0;
}
struct alignas(16) Hook {uint32_t address,size;const char* name;uint32_t reserved;};
__attribute__((section(".syhks00"),used)) static Hook hook={0x55de73,6,"CompareNativeSync",0};
