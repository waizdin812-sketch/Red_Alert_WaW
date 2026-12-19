// Executes only original pure-distance instructions; never starts the game.
#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <algorithm>
struct Vector { int32_t x,y,z; };
struct Distance { uint32_t low,high,sqrt_bits; };
using Batch = int(__cdecl*)(const Vector*,size_t,uint16_t,const uint32_t*,uint32_t,Distance*);
using Shutdown = void(__cdecl*)();
using Used = uint32_t(__cdecl*)();
static unsigned char* reference_image=nullptr;
static uint64_t original(const Vector& v, uint16_t control) {
    uint32_t low,high;
    const Vector* input=&v;
    const auto entry=reference_image+0x1C380;
    asm volatile("fldcw %3; call *%4" : "=a"(low), "=d"(high), "+c"(input)
        : "m"(control), "r"(entry) : "memory", "cc", "st");
    return (uint64_t(high)<<32)|low;
}
static bool map_original() {
    FILE* file=std::fopen("../../../gamemd.exe","rb");
    if (!file) { std::perror("open reference"); return false; }
    std::fseek(file,0,SEEK_END); const long size=std::ftell(file); std::rewind(file);
    if (size!=6479872) { std::printf("reference size %ld\n",size); std::fclose(file); return false; }
    std::vector<unsigned char> bytes(size);
    bool ok=std::fread(bytes.data(),1,bytes.size(),file)==bytes.size(); std::fclose(file);
    if (!ok) { std::puts("reference read failed"); return false; }
    auto dos=reinterpret_cast<const IMAGE_DOS_HEADER*>(bytes.data());
    auto pe=reinterpret_cast<const IMAGE_NT_HEADERS32*>(bytes.data()+dos->e_lfanew);
    auto image=static_cast<unsigned char*>(VirtualAlloc(nullptr,
        pe->OptionalHeader.SizeOfImage,MEM_RESERVE|MEM_COMMIT,PAGE_EXECUTE_READWRITE));
    if (!image) {
        std::printf("map failed error=%lu size=%lu\n",GetLastError(),pe->OptionalHeader.SizeOfImage);
        return false;
    }
    auto section=IMAGE_FIRST_SECTION(pe);
    for (unsigned i=0;i<pe->FileHeader.NumberOfSections;++i)
        std::memcpy(image+section[i].VirtualAddress,bytes.data()+section[i].PointerToRawData,section[i].SizeOfRawData);
    // Only these three leaf helpers are executed. Their relative calls remain
    // unchanged; relocate their seven absolute data operands, no arithmetic.
    const uint32_t operands[]={0x4CAC46,0x4CAC55,0x4CAC5C,0x4CAC69,0x4CAC9C,0x7C5F15,0x7C5F28};
    for (uint32_t address:operands) {
        uint32_t value;
        std::memcpy(&value,image+address-0x400000,4);
        value+=uint32_t(reinterpret_cast<uintptr_t>(image))-0x400000;
        std::memcpy(image+address-0x400000,&value,4);
    }
    reference_image=image;
    FlushInstructionCache(GetCurrentProcess(),image,pe->OptionalHeader.SizeOfImage);
    return true;
}
static int64_t ticks() { LARGE_INTEGER v; QueryPerformanceCounter(&v); return v.QuadPart; }
int main() {
    if (!map_original()) { std::puts("Cannot map reference EXE"); return 1; }
    const auto table=reinterpret_cast<const uint32_t*>(reference_image+0x4650BC);
    uint32_t seed=5901;
    std::vector<Vector> rows(16384);
    for (auto& v:rows) {
        seed=1664525*seed+1013904223; v.x=int32_t(seed);
        seed=1664525*seed+1013904223; v.y=int32_t(seed);
        seed=1664525*seed+1013904223; v.z=int32_t(seed);
    }
    rows[0]={0,0,0}; rows[1]={3,4,0}; rows[2]={INT32_MIN,INT32_MIN,INT32_MIN};
    std::vector<Distance> output(rows.size());
    for (unsigned cycle=0;cycle<5;++cycle) {
#ifdef TEST_UNIFIED
        HMODULE module = LoadLibraryW(L".\\duohe.dll");
#else
        HMODULE module=LoadLibraryW(L".\\duohe_distance_candidate.dll");
#endif
        if (!module) return 2;
        auto batch=reinterpret_cast<Batch>(GetProcAddress(module,"distance_batch"));
#ifdef TEST_UNIFIED
        auto shutdown = reinterpret_cast<Shutdown>(GetProcAddress(module, "duohe_shutdown"));
#else
        auto shutdown=reinterpret_cast<Shutdown>(GetProcAddress(module,"distance_shutdown"));
#endif
        auto used=reinterpret_cast<Used>(GetProcAddress(module,"distance_workers_used"));
        if (!batch || !shutdown || !used) return 3;
        const uint16_t controls[]={0x7F,0x47F,0x87F,0xC7F,0x27F,0x67F,0xA7F,0xE7F,0x37F,0x77F,0xB7F,0xF7F};
        for (uint16_t cw:controls) {
            for (unsigned lanes:{1u,4u}) {
                if (batch(rows.data(),rows.size(),cw,table,lanes,output.data()) || used()!=lanes) return 4;
                for (size_t i=0;i<rows.size();++i) {
                    const auto wanted=original(rows[i],cw);
                    if (((uint64_t(output[i].high)<<32)|output[i].low)!=wanted) {
                        std::printf("mismatch cycle=%u cw=%x lanes=%u row=%u\n",cycle,cw,lanes,unsigned(i)); return 5;
                    }
                }
            }
        }
        if (!cycle) {
            LARGE_INTEGER frequency; QueryPerformanceFrequency(&frequency);
            volatile uint64_t sink=0;
            std::vector<Vector> copied(rows.size());
            for (size_t n:{32u,128u,512u,2048u,8192u,16384u}) {
                std::vector<int64_t> serial,parallel;
                for (unsigned repeat=0;repeat<31;++repeat) {
                    for (unsigned order=0;order<2;++order) {
                        const auto start=ticks();
                        if ((repeat+order)%2) {
                            std::copy_n(rows.data(),n,copied.data());
                            if (batch(copied.data(),n,0xE7F,table,4,output.data())) return 6;
                            parallel.push_back(ticks()-start);
                        } else {
                            for (size_t i=0;i<n;++i) sink^=original(rows[i],0xE7F);
                            serial.push_back(ticks()-start);
                        }
                    }
                }
                std::sort(serial.begin(),serial.end()); std::sort(parallel.begin(),parallel.end());
                std::printf("timing n=%u original_us=%.3f parallel_copy_us=%.3f\n",unsigned(n),
                    double(serial[15])*1e6/frequency.QuadPart,double(parallel[15])*1e6/frequency.QuadPart);
            }
            (void)sink;
        }
        shutdown(); shutdown(); if (!FreeLibrary(module)) return 7;
        std::printf("cycle %u: 12 controls, 16384 vectors, original EXE match, four lanes, unload OK\n",cycle);
        std::fflush(stdout);
    }
    return 0;
}
