/* Native gamemd.exe implementation of PromotedSound=.
   This runs at the unit promotion path and never depends on Ares. */
typedef unsigned char B;
typedef void *P;
typedef int (__thiscall *ReadString)(void *, const char *, const char *,
                                     const char *, char *, int);
typedef void *(__thiscall *GetType)(void *);

#define RULES_INI 0x887048
#define READ_STRING 0x528A10
#define VOX_ARRAY 0xB1D4A0
#define PLAY_INDEX 0x752480
#define SITE_CONTINUE 0x702FFC

static int ascii_equal(const char *a, const char *b) {
    unsigned char x, y;
    if (!a || !b) return 0;
    while (*a || *b) {
        x=(unsigned char)*a++; y=(unsigned char)*b++;
        if (x>='a' && x<='z') x-=32;
        if (y>='a' && y<='z') y-=32;
        if (x!=y) return 0;
    }
    return 1;
}

static int find_vox(const char *name) {
    void **items = *(void ***)((B *)VOX_ARRAY + 4);
    int count = *(int *)((B *)VOX_ARRAY + 0x10), i;
    if (!items || count <= 0 || count > 4096) return -1;
    for (i=0; i<count; ++i) {
        void *vox=items[i];
        if (vox && ascii_equal((const char *)vox, name)) return i;
    }
    return -1;
}

static void play_promoted_sound(void *unit) {
    void *ini, *type, **vt;
    char name[96];
    int index;
    if (!unit) return;
    vt=*(void ***)unit;
    if (!vt || !vt[0x84/4]) return;
    type=((GetType)vt[0x84/4])(unit);
    ini=*(void **)RULES_INI;
    if (!type || !ini) return;
    name[0]=0;
    if (!((ReadString)READ_STRING)(ini, (const char *)type+0x24,
                                   "PromotedSound", "", name, sizeof(name))) return;
    name[sizeof(name)-1]=0;
    index=find_vox(name);
    if (index < 0) return;
    __asm {
        mov ecx, index
        mov edx, -1
        push -1
        mov eax, PLAY_INDEX
        call eax
    }
}

__declspec(dllexport) __declspec(naked) void __cdecl promoted_sound_hook(void) {
    __asm {
        pushad
        push edi
        call play_promoted_sound
        add esp, 4
        popad
        mov eax, [edi]
        mov ecx, edi
        call dword ptr [eax+38h]
        mov eax, SITE_CONTINUE
        jmp eax
    }
}
