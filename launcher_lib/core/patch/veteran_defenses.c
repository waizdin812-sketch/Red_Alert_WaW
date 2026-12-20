/* Country VeteranDefenses type-list support for the NPSE 359 game image. */
typedef unsigned char byte;
typedef int (__thiscall *ReadString)(void *, const char *, const char *, const char *, char *, int);

#define RULES_INI_POINTER 0x00887048
#define INI_READ_STRING 0x00528A10
#define HOUSE_TYPE_OFFSET 0x34
#define HOUSE_OWNER_OFFSET 0x21C
#define BUILDING_VETERANCY_OFFSET 0x150
#define DEFENSE_LIST_BUFFER 1024
#define TYPE_ID_OFFSET 0x24

static int token_matches(const char *token, const char *type_id) {
    const char *end = token;
    while (*end && *end != ',') ++end;
    while (token < end && (*token == ' ' || *token == '\t')) ++token;
    while (end > token && (end[-1] == ' ' || end[-1] == '\t')) --end;
    if (end - token > 31) return 0;
    const char *type_end = type_id;
    while (*type_end) ++type_end;
    if (end - token != type_end - type_id) return 0;
    while (token < end) {
        char left = *token++;
        char right = *type_id++;
        if (left >= 'a' && left <= 'z') left -= 'a' - 'A';
        if (right >= 'a' && right <= 'z') right -= 'a' - 'A';
        if (left != right) return 0;
    }
    return 1;
}

__declspec(dllexport) void __cdecl apply_veterancy(void *building, void *building_type) {
    if (!building || !building_type) return;
    void *owner = *(void **)((byte *)building + HOUSE_OWNER_OFFSET);
    if (!owner) return;
    void *house_type = *(void **)((byte *)owner + HOUSE_TYPE_OFFSET);
    if (!house_type) return;

    void *ini = *(void **)RULES_INI_POINTER;
    if (!ini) return;
    const char *section = (const char *)house_type + TYPE_ID_OFFSET;
    const char *type_id = (const char *)building_type + TYPE_ID_OFFSET;
    char list[DEFENSE_LIST_BUFFER];
    list[0] = 0;
    ((ReadString)INI_READ_STRING)(ini, section, "VeteranDefenses", "", list, sizeof(list));
    list[sizeof(list) - 1] = 0;

    const char *token = list;
    while (*token) {
        if (token_matches(token, type_id)) {
            *(volatile unsigned int *)((byte *)building + BUILDING_VETERANCY_OFFSET) = 0x3F800000;
            return;
        }
        while (*token && *token != ',') ++token;
        if (*token == ',') ++token;
    }
}
