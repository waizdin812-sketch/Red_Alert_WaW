/* Resolve a cameo override from any live local-player building. */
typedef unsigned char B;
typedef void *P;
#define PTR(p,o) (*(P *)((B *)(p)+(o)))
#define I(p,o) (*(int *)((B *)(p)+(o)))
#define U(p,o) (*((B *)(p)+(o)))
typedef int (__thiscall *ReadString)(void *, const char *, const char *, const char *, char *, int);
typedef void *(__fastcall *LoadFile)(const char *, int);

static const char prefix[] = "CameoChangeTo.";
static const char altprefix[] = "AltCameoChangeTo.";
static const char empty[] = "";

__declspec(dllexport) void *find_cameo(void *type, int starred) {
    void *house, **buildings, *building, *bt, *ini;
    int count, i, n;
    char key[64], value[128];
    const char *p, *id;
    if (!type) return 0;
    house = *(void **)0xA83D4C;
    if (!house) return 0;
    buildings = (void **)PTR(house, 0x6c);
    count = I(house, 0x78);
    if (!buildings || count <= 0 || count > 5000) return 0;
    ini = *(void **)0x887048;
    if (!ini) return 0;
    id = (const char *)type + 0x24;
    if (!*id) return 0;
    p = starred ? altprefix : prefix;
    for (n = 0; *p && n < 63; ++p) key[n++] = *p;
    while (*id && n < 63) key[n++] = *id++;
    if (*id) return 0;
    key[n] = 0;
    for (i = 0; i < count; ++i) {
        building = buildings[i];
        if (!building || PTR(building, 0x21c) != house || !U(building, 0x90) || U(building, 0x81) || I(building, 0x6c) <= 0)
            continue;
        bt = PTR(building, 0x520);
        if (!bt || !*(char *)((B *)bt + 0x24)) continue;
        value[0] = 0;
        if (((ReadString)0x528a10)(ini, (char *)bt + 0x24, key, empty, value, sizeof(value)) && value[0])
            return ((LoadFile)0x5b40b0)(value, 1);
    }
    return 0;
}
