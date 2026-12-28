/* Per-container weapon range additions and passenger opt-out flags. */
typedef unsigned char B;
typedef unsigned int U;
typedef int (__thiscall *ReadInt)(void *, const char *, const char *, int);
typedef unsigned char (__thiscall *ReadBool)(void *, const char *, const char *, int);
typedef double (__thiscall *ReadDouble)(void *, const char *, const char *, double);
typedef void *(__thiscall *GetType)(void *);
extern "C" int _fltused = 0x9875;

#define RULES_INI 0x887048
#define INI_READ_INT 0x5276D0
#define INI_READ_BOOL 0x5295F0
#define GET_TYPE_SLOT 0x84
#define TRANSPORTER 0x11C
#define BUNKER_LINK 0x2E4
#define BUILDING_TYPE 0x520
#define TYPE_ID 0x24
#define NO_OVERRIDE (-2147483647)
#define DOUBLE_SENTINEL (-1234567.0)

static void *techno_type(void *techno) {
    void **vtable;
    if (!techno) return 0;
    vtable = *(void ***)techno;
    if (!vtable || !vtable[GET_TYPE_SLOT / 4]) return 0;
    return ((GetType)vtable[GET_TYPE_SLOT / 4])(techno);
}

static float read_multiplier(void *ini, const char *section, const char *key,
                             float fallback) {
    double value;
    if (!ini || !section) return fallback;
    value = ((ReadDouble)0x5283D0)(ini, section, key, (double)DOUBLE_SENTINEL);
    if (value == DOUBLE_SENTINEL) return fallback;
    if (value < 0.0 || value > 1000000.0) return fallback;
    return (float)value;
}

static float bunker_multiplier(void *unit, unsigned int offset, const char *key) {
    void *rules = *(void **)0x8871E0;
    void *ini = *(void **)RULES_INI;
    void *unit_type = techno_type(unit);
    void *bunker, *bunker_type;
    float fallback;
    if (!rules) return 1.0f;
    fallback = *(float *)((B *)rules + offset);
    if (!ini || !unit_type) return fallback;
    if (!((ReadBool)INI_READ_BOOL)(ini, (const char *)unit_type + TYPE_ID,
                                   "BunkerBonus", 1)) return 1.0f;
    bunker = *(void **)((B *)unit + BUNKER_LINK);
    if (!bunker) return fallback;
    bunker_type = *(void **)((B *)bunker + BUILDING_TYPE);
    if (!bunker_type) return fallback;
    return read_multiplier(ini, (const char *)bunker_type + TYPE_ID, key, fallback);
}

__declspec(dllexport) float __cdecl bunker_damage(void *unit) {
    return bunker_multiplier(unit, 0xF4C, "BunkerDamageMultiplier");
}

__declspec(dllexport) float __cdecl bunker_rof(void *unit) {
    return bunker_multiplier(unit, 0xF50, "BunkerROFMultiplier");
}

__declspec(dllexport) float __cdecl open_topped_damage(void *passenger) {
    void *rules = *(void **)0x8871E0;
    void *ini = *(void **)RULES_INI;
    void *passenger_type = techno_type(passenger);
    void *transport, *transport_type;
    float fallback;
    if (!rules) return 1.0f;
    fallback = *(float *)((B *)rules + 0xF58);
    if (!ini || !passenger_type) return fallback;
    if (!((ReadBool)INI_READ_BOOL)(ini, (const char *)passenger_type + TYPE_ID,
                                   "OpenToppedBonus", 1)) return 1.0f;
    transport = *(void **)((B *)passenger + TRANSPORTER);
    transport_type = techno_type(transport);
    if (!transport_type) return fallback;
    return read_multiplier(ini, (const char *)transport_type + TYPE_ID,
                           "OpenToppedDamageMultiplier", fallback);
}

__declspec(dllexport) int __cdecl open_topped_range(void *rules, void *passenger) {
    void *ini = *(void **)RULES_INI;
    void *passenger_type = techno_type(passenger);
    void *transport, *transport_type;
    if (!rules) return 0;
    int value;
    if (!ini || !passenger_type) return *(int *)((B *)rules + 0xF5C);
    if (!((ReadBool)INI_READ_BOOL)(ini, (const char *)passenger_type + TYPE_ID,
                                   "OpenToppedBonus", 1)) return 0;
    transport = *(void **)((B *)passenger + TRANSPORTER);
    transport_type = techno_type(transport);
    if (!transport_type) return *(int *)((B *)rules + 0xF5C);
    value = ((ReadInt)INI_READ_INT)(ini, (const char *)transport_type + TYPE_ID,
                                    "OpenToppedRangeBonus", NO_OVERRIDE);
    return value == NO_OVERRIDE ? *(int *)((B *)rules + 0xF5C) : value;
}

__declspec(dllexport) int __cdecl bunker_range(void *rules, void *unit) {
    void *ini = *(void **)RULES_INI;
    void *unit_type = techno_type(unit);
    void *bunker, *bunker_type;
    if (!rules) return 0;
    int value;
    if (!ini || !unit_type) return *(int *)((B *)rules + 0xF54);
    if (!((ReadBool)INI_READ_BOOL)(ini, (const char *)unit_type + TYPE_ID,
                                   "BunkerBonus", 1)) return 0;
    bunker = *(void **)((B *)unit + BUNKER_LINK);
    if (!bunker) return *(int *)((B *)rules + 0xF54);
    bunker_type = *(void **)((B *)bunker + BUILDING_TYPE);
    if (!bunker_type) return *(int *)((B *)rules + 0xF54);
    value = ((ReadInt)INI_READ_INT)(ini, (const char *)bunker_type + TYPE_ID,
                                    "BunkerWeaponRangeBonus", NO_OVERRIDE);
    return value == NO_OVERRIDE ? *(int *)((B *)rules + 0xF54) : value;
}
