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
#define DEFAULT_VOICE ((const char *)0x843138)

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

extern "C" __declspec(dllexport) const char *__cdecl promoted_sound_hook(void *unit) {
    void *ini=*(void **)RULES_INI;
    if(!unit || !ini) return DEFAULT_VOICE;
    void **vt=*(void ***)unit;
    void *type=((GetType)vt[0x84/4])(unit);
    char name[96];
    if(!type || !((ReadString)READ_STRING)(ini,(const char *)type+0x24,
                   "PromotedSound","",name,sizeof(name))) return DEFAULT_VOICE;
    name[sizeof(name)-1]=0;
    int index=find_vox(name);
    if(index<0) return DEFAULT_VOICE;
    return (*(const char ***)((B *)VOX_ARRAY+4))[index];
}
