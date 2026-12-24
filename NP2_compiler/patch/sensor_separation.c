/* NPSE 359 independent sonar. No CRT, allocation, timers or cached cell state. */
typedef unsigned char B;
typedef unsigned int U;
#define I(p,o) (*(int *)((B *)(p)+(o)))
#define P(p,o) (*(void **)((B *)(p)+(o)))
#define BYTE(p,o) (*((B *)(p)+(o)))
typedef void *(__thiscall *GetType)(void *);
typedef B (__thiscall *ReadBool)(void *,const char *,const char *,B);
static void *type_of(void *p) { return ((GetType)P(P(p,0),0x84))(p); }
/* +DF4 is TechnoType alignment padding, included in native raw type saves. */
extern "C" void load_config(void *t, void *ini, const char *section) {
    int enabled=((ReadBool)0x5295f0)(ini,section,"Sensors",BYTE(t,0xc9d));
    int radius=I(t,0x5f0); /* already parsed by the intercepted instruction */
    int sub=((ReadBool)0x5295f0)(ini,section,"SensorsAntiSub",1);
    int cloak=((ReadBool)0x5295f0)(ini,section,"SensorsAntiCloak",2);
    /* Keep accepting the previously misspelled key when the canonical key
       is absent. The out-of-range default distinguishes absence from no. */
    if(cloak>1) cloak=((ReadBool)0x5295f0)(ini,section,"SensorsAnticloak",1);
    /* Only anti-cloak detectors contribute to native cell counters. */
    BYTE(t,0xc9d)=enabled && cloak;
    if(!enabled || !cloak) I(t,0x5f0)=0;
    I(t,0xdf4)=enabled && radius>0 && radius<=255 ?
        (0x534e0000 | radius | (sub?0x100:0) | (cloak?0x200:0)) : 0;
}
extern "C" int detect_from(void *target,void *u) {
    void *t; int r,dx,dy;
    if(!u || !BYTE(u,0x90) || !BYTE(u,0x74) || BYTE(u,0x81)
        || I(u,0x6c)<=0 || P(u,0x11c)) return 0;
    t=type_of(u); r=I(t,0xdf4);
    if((r&0xfffffc00)!=0x534e0000) return 0;
    if(!(r & (BYTE(type_of(target),0xd69)?0x100:0x200))) return 0;
    r &= 255;
    dx=I(u,0x9c)/256-I(target,0x9c)/256;
    dy=I(u,0xa0)/256-I(target,0xa0)/256;
    if(dx<=-r || dx>=r || dy<=-r || dy>=r) return 0;
    return dx*dx+dy*dy<r*r;
}
extern "C" int detect(void *target,int house,void *cell) {
    int i,n; void **items;
    if(!target || house<0 || house>=24) return 0;
    /* All ground cloak sources use the querying house's detector coverage.
       Cell +78 is the cloak field itself and grants no detection to enemies. */
    if(!BYTE(type_of(target),0xd69)) {
        if(cell && *(short *)((B *)cell+0x7c+house*2)>0) return 1;
        /* During a cloak transition or inside a generator field a detector
           may not yet have a counter. Verify actual nearby coverage. */
        if(!I(target,0x220)) {
            void *owner=P(target,0x21c);
            int index=owner ? I(owner,0x30) : -1;
            if(!cell || index<0 || index>=24 ||
               !((U)I(cell,0x78) & (1u<<index))) return 0;
        }
    }
    n=*(int *)0xa8ec88; items=*(void ***)0xa8ec7c;
    if(n<0 || n>100000 || !items) return 0;
    for(i=0;i<n;i++) {
        void *u=items[i],*owner;
        if(!u) continue;
        owner=P(u,0x21c);
        if(owner && I(owner,0x30)==house && detect_from(target,u)) return 1;
    }
    return 0;
}
