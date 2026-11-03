// Diagnostic-only x86 Syringe gate. Loaded only in an explicit test copy.
// Does not run under DllMain or modify simulation state. Timeout fails open.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>

struct __declspec(align(16)) HookDeclaration {
    unsigned address, size;
    const char* name;
};
#pragma section(".syhks00", read, write)
extern "C" __declspec(allocate(".syhks00")) HookDeclaration WawGateHook =
    {0x52BA60,5,"WawReGate"};
#pragma comment(linker,"/include:_WawGateHook")
#pragma comment(linker,"/export:WawReGate=_WawReGate")
#ifndef WAW_RE_CAPTURE_ONLY
extern "C" __declspec(allocate(".syhks00")) HookDeclaration WawInstanceHook =
    {0x6BBE56,5,"WawReInstance"};
#pragma comment(linker,"/include:_WawInstanceHook")
#pragma comment(linker,"/export:WawReInstance=_WawReInstance")
extern "C" DWORD __cdecl WawReInstance(void*) {
    char flag[2]={};
    // Explicit test-only opt-in; skip the application's singleton mutex.
    // Matches the local yrpp-spawner SkipCreateAppMutex control-flow boundary.
    if(GetEnvironmentVariableA("WAW_RE_LOCAL_PAIR",flag,sizeof(flag))==1 && flag[0]=='1')
        return 0x6BBEE3;
    return 0;
}
#endif
static volatile LONG entered=0;

extern "C" DWORD __cdecl WawReGate(void*) {
    if(InterlockedCompareExchange(&entered,1,0)!=0) return 0;
    char token[65]={},readyName[128]={},releaseName[128]={};
    char acceptedName[128]={},expiredName[128]={};
    DWORD size=GetEnvironmentVariableA("WAW_RE_GATE_TOKEN",token,sizeof(token));
    if(size!=32) return 0;
    for(DWORD i=0;i<size;++i)
        if(!((token[i]>='0' && token[i]<='9') || (token[i]>='a' && token[i]<='f'))) return 0;
    sprintf_s(readyName,"Local\\WawReReady_%s",token);
    sprintf_s(releaseName,"Local\\WawReRelease_%s",token);
    sprintf_s(acceptedName,"Local\\WawReAccepted_%s",token);
    sprintf_s(expiredName,"Local\\WawReExpired_%s",token);
    HANDLE ready=OpenEventA(EVENT_MODIFY_STATE,FALSE,readyName);
    HANDLE release=OpenEventA(SYNCHRONIZE,FALSE,releaseName);
    HANDLE accepted=OpenEventA(EVENT_MODIFY_STATE,FALSE,acceptedName);
    HANDLE expired=OpenEventA(EVENT_MODIFY_STATE,FALSE,expiredName);
    if(ready && release && accepted && expired) {
        SetEvent(ready);
        DWORD status=WaitForSingleObject(release,30000);
        SetEvent(status==WAIT_OBJECT_0 ? accepted : expired);
    }
    if(ready) CloseHandle(ready);
    if(release) CloseHandle(release);
    if(accepted) CloseHandle(accepted);
    if(expired) CloseHandle(expired);
    return 0; // Syringe executes original MOV EAX,0x2F30 and resumes.
}
