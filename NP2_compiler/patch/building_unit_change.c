/* Convert existing human infantry and ground units when a building registers. */
typedef unsigned char B;
typedef unsigned int U;
#define P(p,o) (*(void **)((B *)(p)+(o)))
#define I(p,o) (*(int *)((B *)(p)+(o)))
#define BYTE(p,o) (*((B *)(p)+(o)))

#define RULES_INI 0x887048
#define TECHNO_DATA 0xA8EC7C
#define TECHNO_COUNT 0xA8EC88
#define INFANTRY_TYPES 0xA8E348
#define UNIT_TYPES 0xA83CE0
#define GET_KEY_COUNT 0x526960
#define GET_KEY_NAME 0x526CC0
#define READ_STRING 0x528A10
#define FIND_INDEX 0x7C8D20
#define HOUSE_REMOVE 0x4FF550
#define HOUSE_REGISTER 0x4FF700
#define INFANTRY_TYPE_VTABLE 0x7EB610
#define UNIT_TYPE_VTABLE 0x7F6218
#define HUMAN_CONTROLLED 0x50B730

typedef int (__thiscall *GetKeyCount)(void *, const char *);
typedef const char *(__thiscall *GetKeyName)(void *, const char *, int);
typedef int (__thiscall *ReadString)(void *, const char *, const char *,
                                     const char *, char *, int);
typedef int (__cdecl *StrIcmp)(const char *, const char *);

static int prefix_equal(const char *s, const char *prefix) {
    while (*prefix) {
        char a=*s++, b=*prefix++;
        if (a>='a' && a<='z') a-=32;
        if (b>='a' && b<='z') b-=32;
        if (a!=b) return 0;
    }
    return 1;
}

static void *find_type(U table, const char *id) {
    void **items;
    int count, i;
    if (!table) return 0;
    items=*(void ***)(table+4);
    count=*(int *)(table+0x10);
    if (!items || count<0 || count>4096) return 0;
    for (i=0;i<count;i++) {
        void *t=items[i];
        if (t && ((StrIcmp)FIND_INDEX)((const char *)t+0x24,id)==0) return t;
    }
    return 0;
}

static int live_type_kind(void *unit, void *type) {
    U vt;
    if (!unit || !type) return 0;
    vt=(U)P(unit,0);
    if (!vt) return 0;
    if (vt==0x7EB058 && P(unit,0x6c0)==type) return 1;
    if (vt==0x7F5C70 && P(unit,0x6c4)==type) return 2;
    return 0;
}

static void convert_one(void *house, void *unit, void *from, void *to, int kind) {
    int hp, old_max, new_max, new_hp;
    if (!house || !unit || !from || !to || from==to) return;
    if (live_type_kind(unit,from)!=kind) return;
    if (P(unit,0x21c)!=house || !BYTE(unit,0x90) || !BYTE(unit,0x74) ||
        BYTE(unit,0x81) || P(unit,0x11c) ||
        I(unit,0x6c)<=0 || I(unit,0xac)==18 || I(unit,0xac)==19) return;
    hp=I(unit,0x6c);
    old_max=I(from,0xa0);
    new_max=I(to,0xa0);
    if (old_max<=0 || new_max<=0) return;
    if (new_max>0x7fffffff/hp) return;
    new_hp=(hp*new_max)/old_max;
    if (new_hp<1) new_hp=1;
    if (new_hp>new_max) new_hp=new_max;

    ((void(__thiscall *)(void *,void *,B))0x5025F0)(house,unit,0);
    ((void(__thiscall *)(void *,void *))HOUSE_REMOVE)(house,unit);
    P(unit,kind==1 ? 0x6c0 : 0x6c4)=to;
    I(unit,0x6c)=new_hp;
    if (kind==1) {
        I(unit,0x6c4)=-1;
        BYTE(unit,0x6e4)=0;
    }
    ((void(__thiscall *)(void *,void *))HOUSE_REGISTER)(house,unit);
    ((void(__thiscall *)(void *,void *,B))0x502A80)(house,unit,0);
}

static void apply_building_rules(void *house, void *building) {
    void *ini,*building_type,**objects;
    const char *section,*key;
    int keys,i,count,j;
    char target_id[96];
    if (!house || !building || (U)P(building,0)!=0x7E3EBC) return;
    if (!((B(__thiscall *)(void *))HUMAN_CONTROLLED)(house)) return;
    if (!BYTE(building,0x90) || BYTE(building,0x81)) return;
    building_type=P(building,0x520);
    if (!building_type) return;
    ini=*(void **)RULES_INI;
    if (!ini) return;
    section=(const char *)building_type+0x24;
    keys=((GetKeyCount)GET_KEY_COUNT)(ini,section);
    if (keys<0 || keys>2048) return;
    objects=*(void ***)TECHNO_DATA;
    count=*(int *)TECHNO_COUNT;
    if (!objects || count<0 || count>8192) return;
    for (i=0;i<keys;i++) {
        key=((GetKeyName)GET_KEY_NAME)(ini,section,i);
        if (!key || !prefix_equal(key,"UnitChangeTo.")) continue;
        {
            const char *source_id=key+13;
            void *from=find_type(INFANTRY_TYPES,source_id);
            void *to;
            int kind=1;
            if (!from) {
                from=find_type(UNIT_TYPES,source_id);
                kind=2;
            }
            if (!from) continue;
            target_id[0]=0;
            ((ReadString)READ_STRING)(ini,section,key,"",target_id,sizeof(target_id));
            target_id[sizeof(target_id)-1]=0;
            if (!target_id[0]) continue;
            to=find_type(kind==1 ? INFANTRY_TYPES : UNIT_TYPES,target_id);
            if (!to || to==from) continue;
            for (j=0;j<count;j++) {
                void *unit=objects[j];
                convert_one(house,unit,from,to,kind);
            }
        }
    }
}

static void *production_source_for(void *house, void *candidate) {
    U candidate_vt;
    void *buildings, *building_type;
    int kind,building_count,i,key_count,j;
    const char *section,*key;
    void *ini=*(void **)RULES_INI;
    char target_id[96];
    if (!ini || !house || !candidate) return 0;
    candidate_vt=(U)P(candidate,0);
    if (candidate_vt==INFANTRY_TYPE_VTABLE) kind=1;
    else if (candidate_vt==UNIT_TYPE_VTABLE) kind=2;
    else return 0;
    if (!((B(__thiscall *)(void *))HUMAN_CONTROLLED)(house)) return 0;
    building_count=I(house,0x78);
    buildings=P(house,0x6c);
    if (building_count<0 || building_count>4096 || !buildings) return 0;
    for (i=0;i<building_count;i++) {
        void *building=((void **)buildings)[i];
        if (!building || P(building,0x21c)!=house || !BYTE(building,0x90) ||
            !BYTE(building,0x74) || BYTE(building,0x81) || I(building,0x6c)<=0 ||
            I(building,0xac)==19 || I(building,0xb4)==19) continue;
        if ((U)P(building,0)!=0x7E3EBC) continue;
        building_type=P(building,0x520);
        if (!building_type) continue;
        section=(const char *)building_type+0x24;
        key_count=((GetKeyCount)GET_KEY_COUNT)(ini,section);
        if (key_count<0 || key_count>1024) continue;
        for (j=0;j<key_count;j++) {
            const char *source_id;
            void *source,*target;
            key=((GetKeyName)GET_KEY_NAME)(ini,section,j);
            if (!key || !prefix_equal(key,"ProductionChangeTo.")) continue;
            source_id=key+19;
            source=find_type(kind==1 ? INFANTRY_TYPES : UNIT_TYPES,source_id);
            if (!source) continue;
            target_id[0]=0;
            ((ReadString)READ_STRING)(ini,section,key,"",
                                      target_id,sizeof(target_id));
            target_id[sizeof(target_id)-1]=0;
            if (!target_id[0]) continue;
            target=find_type(kind==1 ? INFANTRY_TYPES : UNIT_TYPES,target_id);
            if (!target || target==source) continue;
            if (target==candidate) return source;
            if (source==candidate) return (void *)-1;
        }
    }
    return 0;
}

/* Replace only the queried CanBuild type. Native rules then enforce all source
   prerequisites, house restrictions, tech level and current building limits. */
__declspec(naked) void can_build_hook(void) {
    __asm {
        pushfd
        pushad
        mov edx, dword ptr [esp+40]
        /* The native sidebar also asks about buildings, aircraft and other
           types. Leave their input registers and stack entirely untouched. */
        test edx, edx
        jz no_mapping
        cmp dword ptr [edx], INFANTRY_TYPE_VTABLE
        je eligible_type
        cmp dword ptr [edx], UNIT_TYPE_VTABLE
        jne no_mapping
    eligible_type:
        mov eax, dword ptr [esp+24]
        /* ECX is HouseClass and the first stack argument is TechnoType. */
        push edx
        push eax
        call production_source_for
        add esp, 8
        cmp eax, -1
        jne not_source
        popad
        popfd
        xor eax, eax
        ret 0Ch
    not_source:
        test eax, eax
        jz no_mapping
        mov dword ptr [esp+40], eax
    no_mapping:
        popad
        popfd
        sub esp, 3Ch
        mov al, byte ptr [esp+44h]
        push 04F7877h
        ret
    }
}

/* Techno::Unlimbo registers a successful placement after leaving limbo.
   The constructor's earlier House::Register still has an incomplete object. */
void __fastcall building_register_hook(
        void *house, void *unused, void *object, B owner_change) {
    ((void(__thiscall *)(void *,void *,B))0x502A80)(house,object,owner_change);
    apply_building_rules(house,object);
}
