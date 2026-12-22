/* Keep eligible Radar=yes buildings online during ordinary power shortage. */
typedef unsigned char B;
typedef int (__thiscall *ReadBool)(void *, const char *, const char *, int);

#define RULES_INI 0x887048
#define INI_READ_BOOL 0x005295F0
#define BUILDING_TYPE 0x520

static int has_no_power_radar(void *building) {
    void *ini, *type;
    if (!building) return 0;
    ini = *(void **)RULES_INI;
    type = *(void **)((B *)building + BUILDING_TYPE);
    if (!ini || !type) return 0;
    return ((ReadBool)INI_READ_BOOL)(ini, (const char *)type + 0x24,
                                     "NoPowerRadar", 0) != 0;
}

/* Hook replaces the six-byte indirect call at 0x508F20. EAX is the
   BuildingClass, ECX is the same object and EDX its vtable on entry. Save the
   object before calling IsPowerOnline because that virtual call is allowed to
   clobber ECX. When NoPowerRadar is enabled, return the online value to the
   radar scan so ordinary House power shortage cannot disable the radar. */
__declspec(dllexport, naked) void __cdecl no_power_radar_hook(void) {
    __asm {
        push ecx                 /* preserve BuildingClass across virtual call */
        call dword ptr [edx+1D4h]
        push eax                 /* preserve native IsPowerOnline result */
        push dword ptr [esp+4]   /* cdecl has_no_power_radar(building) */
        call has_no_power_radar
        add esp, 4               /* remove helper argument */
        test eax, eax
        jz keep_native_result
        add esp, 8               /* discard result and saved BuildingClass */
        mov eax, 1
        ret
    keep_native_result:
        pop eax
        add esp, 4               /* remove saved BuildingClass */
        ret
    }
}
