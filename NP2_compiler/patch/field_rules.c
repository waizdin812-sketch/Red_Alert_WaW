/* NPSE 359. Each export is compiled separately, without CRT dependencies. */
typedef unsigned char B;
typedef void *P;
#define PTR(p,o) (*(P*)((B*)(p)+(o)))
#define INT(p,o) (*(int*)((B*)(p)+(o)))
#define FLAG(p,o) (*((B*)(p)+(o)))
#define ID(p) ((const char*)(p)+0x24)
#define RULES (*(P*)0x887048)
typedef unsigned char (__thiscall *ReadBool)(P,const char*,const char*,int);
typedef int (__thiscall *ReadText)(P,const char*,const char*,const char*,char*,int);
#define BOOL_KEY(t,key) (((ReadBool)0x5295F0)(RULES,ID(t),key,0))

#if defined(HUNTER) || defined(RADAR)
static int deployed(P b,P house) {
    return b && PTR(b,0x21c)==house && PTR(b,0x520) && FLAG(b,0x74)
        && FLAG(b,0x90) && !FLAG(b,0x81) && INT(b,0x6c)>0
        && INT(b,0xac)!=18 && INT(b,0xac)!=19 && INT(b,0xb4)!=19;
}
#endif

#ifdef HUNTER
static int matches(const char *list,const char *id) {
    while (*list && *list!=';') {
        while (*list==',' || *list==' ' || *list=='\t') ++list;
        const char *p=id;
        while (*list && *list!=',' && *list!=';' && *list!=' ' && *list!='\t') {
            int a=*list++,b=*p;
            if(a>='a' && a<='z') a-=32;
            if(b>='a' && b<='z') b-=32;
            if(a!=b) { p=id; break; }
            ++p;
        }
        if(!*p && (!*list || *list==',' || *list==';' || *list==' ' || *list=='\t')) return 1;
        while(*list && *list!=',' && *list!=';') ++list;
    }
    return 0;
}
extern "C" __declspec(dllexport) P __cdecl hunter(P house) {
    char list[2048];
    P rules=*(P*)0x8871e0;
    P *all=*(P**)0xa8eb44;
    int count=*(int*)0xa8eb50;
    if(!house || !PTR(house,0x34) || !all || !rules || count>65536 || count<=0) return 0;
    list[0]='~'; list[1]=0;
    if(RULES) ((ReadText)0x528a10)(RULES,ID(PTR(house,0x34)),"HSBuildings","~",list,sizeof(list));
    list[sizeof(list)-1]=0;
    for(int i=count-1;i>=0;--i) {
        P b=all[i];
        if(!deployed(b,house)) continue;
        P t=PTR(b,0x520);
        if(list[0]!='~') {
            if(matches(list,ID(t))) return b;
        } else {
            P *types=(P*)PTR(rules,0x1994);
            int n=INT(rules,0x19a0);
            if(types && n<=4096) for(int j=0;j<n;++j) if(types[j]==t) return b;
        }
    }
    return 0;
}
#endif

#ifdef RADAR
extern "C" __declspec(dllexport) int __cdecl radar(P house) {
    P *all=(P*)PTR(house,0x6c);
    int count=INT(house,0x78);
    if(!RULES || !all || count>16384) return 0;
    for(int i=0;i<count;++i) {
        P b=all[i];
        if(!deployed(b,house) || INT(b,0x504) || !FLAG(b,0x660)) continue;
        if(!FLAG(b,0x41b) && (*(int*)0xa8b238 || FLAG(house,0x1ec) || FLAG(house,0x1ed))) continue;
        P t=PTR(b,0x520);
        if(FLAG(t,0x16a4) && BOOL_KEY(t,"NoPowerRadar")) return 1;
    }
    return 0;
}
#endif

#ifdef PARTICLE
// Closest of 32 world-space headings, frame zero north, increasing to west.
// Direction comes from the system line, not each particle's spiral velocity.
extern "C" __declspec(dllexport) int __cdecl particle(P p,P shp,int original) {
    static const short cosine[32]={1024,1004,946,851,724,569,392,200,0,-200,-392,-569,-724,-851,-946,-1004,
        -1024,-1004,-946,-851,-724,-569,-392,-200,0,200,392,569,724,851,946,1004};
    P type=PTR(p,0xac),system=PTR(p,0x124);
    if(!type || !system || !shp || *(short*)((B*)shp+6)<32 || !RULES ||
       !BOOL_KEY(type,"MultiFaceImage")) return original;
    int dx=INT(system,0xd4)-INT(system,0x9c);
    int dy=INT(system,0xd8)-INT(system,0xa0);
    if((!dx && !dy) || dx>200000 || dx< -200000 || dy>200000 || dy< -200000) return original;
    int best=0,frame=0;
    for(int i=0;i<32;++i) {
        int score=-(dx+dy)*cosine[i]+(dy-dx)*cosine[(i+24)&31];
        if(score>best) { best=score; frame=i; }
    }
    return frame;
}
#endif

// These helpers run synchronously in the 359 process. No CRT or new DLL.
#define SLOT(obj,n) PTR(PTR(obj,0),n)
#define HUMAN(h) (((B(__thiscall*)(P))0x50b730)(h))
typedef int (__thiscall *ReadInt)(P,const char*,const char*,int);
#ifdef ROCKER
struct Hit { unsigned victim, frame; int shooter; P house; };
extern "C" __declspec(dllexport) void __cdecl rocker(Hit *table,P victim,P attacker,P wh,P *args) {
    unsigned id=INT(victim,0x10), frame=*(unsigned*)0xa8ed84;
    Hit &hit=table[id&4095];
    if(!args) {
        hit.victim=0;
        if(!id || !attacker || !wh || !RULES || !BOOL_KEY(wh,"RockerFromWarhead")) return;
        hit.victim=id; hit.frame=frame; hit.shooter=INT(attacker,0x10);
        hit.house=PTR(attacker,0x21c);
        return;
    }
    if(!id || hit.victim!=id || frame-hit.frame>150) return;
    hit.victim=0;
    P *units=*(P**)0xa8ec7c;
    for(int i=0;i<*(int*)0xa8ec88;i++){
        P u=units[i];
        if(u && INT(u,0x10)==hit.shooter && INT(u,0x6c)>0 && FLAG(u,0x90)
           && PTR(u,0x21c)==hit.house) { args[3]=u; break; }
    }
    P *houses=*(P**)0xa8022c;
    for(int i=0;i<*(int*)0xa80238;i++) if(houses[i]==hit.house) {args[6]=hit.house;break;}
}
#endif
#ifdef AIRSTRIKE
extern "C" __declspec(dllexport) int __cdecl airstrike(P u,P gun){
    P wh=PTR(gun,0xac);
    if(!wh || !FLAG(wh,0x16c) || !(FLAG(u,0x14)&4) || !RULES) return 0;
    P house=PTR(u,0x21c), loc=PTR(u,0x674);
    if(!house || HUMAN(house) || (unsigned)loc<65536) return 0;
    if(((ReadBool)0x5295f0)(RULES,ID(gun),"FireWhileMoving",1)) return 0;
    return ((B(__stdcall*)(P))SLOT(loc,0x80))(loc)!=0;
}
#endif
#ifdef STRAFE
extern "C" __declspec(dllexport) int __cdecl strafe(P u,P target){
    if(!target || !RULES || INT(u,0)!=0x7e22a4 || INT(u,0xac)!=1 ||
       INT(u,0xbc)<6 || INT(u,0xbc)>9) return 0;
    int idx=((int(__thiscall*)(P,P))SLOT(u,0x2e4))(u,target);
    if((unsigned)idx>=18) return 0;
    P w=((P(__thiscall*)(P,int))SLOT(u,0x3f8))(u,idx);
    P gun=w?PTR(w,0):0, projectile=gun?PTR(gun,0xa0):0;
    return projectile && BOOL_KEY(projectile,"IgnoresFirestorm");
}
#endif
#ifdef UPGRADE
extern "C" __declspec(dllexport) int __cdecl upgrade(P house,P type,int native){
    if(!FLAG(type,0xe88) || INT(type,0x3b8)<=0) return native;
    int total=0;
    P *all=(P*)PTR(house,0x6c);
    for(int i=0;i<INT(house,0x78);i++){
        P b=all[i];
        if(!b || PTR(b,0x21c)!=house || INT(b,0x6c)<=0 || FLAG(b,0x81)) continue;
        for(int j=0;j<3;j++) if(PTR(b,0x5ec+4*j)==type) ++total;
    }
    return total>native?total:native;
}
#endif
#ifdef LIMITS
#define READ(k) (((ReadInt)0x5276d0)(RULES,ID(t),k,0))
extern "C" __declspec(dllexport) int __cdecl limits(P sw,int commit){
    P t=PTR(sw,0x28),h=PTR(sw,0x2c);
    if(!RULES || !t || !h) return commit!=2;
    if(commit==2) return READ("ActionLimit")>0;
    int max=READ("ActionLimit"), overall=READ("OverallActionLimit"), cost=READ("Cost");
    if((max>0 && INT(sw,0x3c)>=max) || (overall>0 && INT(sw,0x44)>=overall)) return 0;
    if(!HUMAN(h)){
        char list[64];
        int difficulty=INT(h,0x184);
        if((unsigned)difficulty<3 && ((ReadText)0x528a10)(RULES,ID(t),"ActionDifficulty","",list,64)>0){
            int col=0;
            for(char *s=list;*s && *s!=';';++s){
                if(*s==',') ++col;
                if(col==2-difficulty && *s=='0') return 0;
            }
        }
    }
    if(cost>0){
        P wallet=(B*)h+0x24;
        if(((int(__stdcall*)(P))SLOT(wallet,0x18))(wallet)<cost) return 0;
    }
    if(commit){
        if(cost>0) ((void(__thiscall*)(P,int))0x4f9790)(h,cost);
        if(max>0) ++INT(sw,0x3c);
        if(overall>0) ++INT(sw,0x44);
    }
    return 1;
}
#endif
