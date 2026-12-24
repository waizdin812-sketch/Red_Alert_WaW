/* Opt-out from MoveSound while an IdleRate unit's locomotor is stationary. */
typedef unsigned char B;
typedef unsigned int U;
typedef int (__thiscall *ReadBool)(void *, const char *, const char *, int);
typedef void *(__thiscall *GetTechnoType)(void *);
typedef int (__stdcall *IsMovingNow)(void *);

#define RULES_INI 0x887048
#define READ_BOOL 0x5295F0
#define GET_TECHNO_TYPE_SLOT 0x84
#define LOCOMOTOR_OFFSET 0x670
#define IS_MOVING_NOW_SLOT 0x8C
#define AUDIO7_OFFSET 0x544
#define AUDIO_SHUTUP 0x406060

static int move_sound_when_idle_is_disabled(void *foot) {
    void *type, *locomotor, *ini;
    void **vtable;
    if (!foot) return 0;
    vtable = *(void ***)foot;
    if (!vtable || !vtable[GET_TECHNO_TYPE_SLOT / 4]) return 0;
    type = ((GetTechnoType)vtable[GET_TECHNO_TYPE_SLOT / 4])(foot);
    if (!type) return 0;
    ini = *(void **)RULES_INI;
    if (!ini) return 0;
    if (((ReadBool)READ_BOOL)(ini, (const char *)type + 0x24,
                              "MoveSoundWhenIdle", 1)) return 0;
    locomotor = *(void **)((B *)foot + LOCOMOTOR_OFFSET);
    /* Uninitialized / non-locomotor foot classes can keep small enum-like
       sentinels here.  A null-only check dereferenced values such as 0x1E
       through the vtable and caused the documented 0xD6708B access violation. */
    if ((unsigned int)locomotor < 0x10000) return 0;
    vtable = *(void ***)locomotor;
    if (!vtable || !vtable[IS_MOVING_NOW_SLOT / 4]) return 0;
    return !((IsMovingNow)vtable[IS_MOVING_NOW_SLOT / 4])(locomotor);
}

__declspec(dllexport, naked) void __cdecl move_sound_hook(void) {
    __asm {
        pushfd
        pushad
        push esi
        call move_sound_when_idle_is_disabled
        add esp, 4
        test eax, eax
        jz original_check
        lea ecx, [esi+544h]
        mov eax, AUDIO_SHUTUP
        call eax
        popad
        popfd
        mov eax, 004DAAEEh
        jmp eax
    original_check:
        popad
        popfd
        cmp byte ptr [esi+53Ch], bl
        jne skip_sound
        mov eax, 004DAA70h
        jmp eax
    skip_sound:
        mov eax, 004DAAEEh
        jmp eax
    }
}
