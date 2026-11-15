/* NPSE 359 prototype. Install only in the isolated fixture until verified. */
#include "infantry_shield_core.h"
typedef unsigned int U;
typedef unsigned char B;
#define I(p,o) (*(int*)((B*)(p)+(o)))
#define P(p,o) (*(void**)((B*)(p)+(o)))
#define SLOT(p,o) (*(U*)(*(U*)(p)+(o)))
typedef struct Entry {void *unit; int id; WawInfantryShieldState state; void *anim; int seen;} Entry;
static Entry entries[8192];
typedef struct TypeConfig {void *type; WawInfantryShieldConfig value;} TypeConfig;
static TypeConfig type_configs[8192];
static int last_frame = -1;
extern "C" __declspec(dllexport) int shield_debug[8];
int shield_debug[8];

static int same(const char *a,const char *b){while(*a&&*a==*b){a++;b++;}return *a==*b;}
static int read_int(void *type,const char *key,int fallback){
 char s[32];int n=0,i=0,negative=0;void *ini=*(void**)0x887048;
 if(!ini)return fallback;
 ((int(__thiscall*)(void*,const char*,const char*,const char*,char*,U))0x528a10)(ini,(char*)type+0x24,key,"",s,32);s[31]=0;
 if(!s[0])return fallback;
 if(s[0]=='-'){negative=1;i++;}
 for(;s[i];i++){if(s[i]<'0'||s[i]>'9'||n>1000000)return fallback;n=n*10+s[i]-'0';}
 return negative?-n:n;
}
static WawInfantryShieldConfig config(void *u){
 WawInfantryShieldConfig c;void *t=P(u,0x6c0);int i;
 for(i=0;i<8192;i++){if(type_configs[i].type==t)return type_configs[i].value;if(!type_configs[i].type)break;}
 c.enabled=read_int(t,"InfantryShield.Enabled",1);
 c.trigger_percent=read_int(t,"InfantryShield.TriggerPercent",40);
 c.capacity=read_int(t,"InfantryShield.Capacity",100);
 if(i<8192){type_configs[i].type=t;type_configs[i].value=c;}return c;
}
static Entry *find(void *u){
 U start=((U)u>>4)&8191;int i,id=I(u,0x10);
 for(i=0;i<8192;i++){Entry *e=&entries[(start+i)&8191];
  if(e->unit==u&&e->id==id)return e;
 }return 0;
}
static Entry *obtain(void *u){
 Entry *e=find(u);U start=((U)u>>4)&8191;int i; if(e)return e;
 for(i=0;i<8192;i++){e=&entries[(start+i)&8191];if(!e->unit){
 e->unit=u;e->id=I(u,0x10);e->anim=0;e->seen=0;waw_shield_init(&e->state);return e;}}return 0;
}
static int anim_alive(void *a){int i,n=*(int*)0xa8e9b8;void **v=*(void***)0xa8e9ac;
 if(!a||n<0||n>100000)return 0;for(i=0;i<n;i++)if(v[i]==a)return 1;return 0;}
static void kill_anim(Entry *e){if(anim_alive(e->anim))((void(__thiscall*)(void*))SLOT(e->anim,0xf8))(e->anim);e->anim=0;}
static void *anim_type(void){int i,n=*(int*)0x8b4160;void **v=*(void***)0x8b4154;
 if(n<0||n>20000)return 0;for(i=0;i<n;i++)if(same((char*)v[i]+0x24,"WAWSHLD"))return v[i];return 0;}
static void visual(Entry *e){void *a,*t;if(e->state.remaining<=0){kill_anim(e);return;}
 if(anim_alive(e->anim))return;e->anim=0;t=anim_type();if(!t)return;
 a=((void*(__cdecl*)(U))0x7c8e17)(0x1c8);if(!a)return;
 a=((void*(__thiscall*)(void*,void*,void*,int,int,U,int,B))0x421ea0)(a,t,(B*)e->unit+0x9c,0,255,0x600,0,0);
 if(!a)return;((void(__thiscall*)(void*,void*))0x424b50)(a,e->unit);e->anim=a;
}
static void __cdecl absorb(void *u,int *damage,int ignore){Entry *e;
 if(*(U*)u!=0x7eb058||I(u,0x6c)<=0)return;
 e=obtain(u);if(!e)return;*damage=waw_shield_absorb(&e->state,*damage,ignore);
}
static void __cdecl after_damage(void *u){Entry *e;WawInfantryShieldConfig c;
 if(*(U*)u!=0x7eb058)return;e=obtain(u);if(!e)return;
 c=config(u);waw_shield_try_activate(&e->state,&c,I(u,0x6c),I(P(u,0x6c0),0xa0));
}
static void __cdecl tick(void){int f=*(int*)0xa8ed84,i,n;void **v;Entry *e;
 shield_debug[0]++;shield_debug[1]=f;
 if(f==last_frame)return;last_frame=f;n=*(int*)0xa83df8;v=*(void***)0xa83dec;
 if(n<0||n>100000)return;
 shield_debug[2]=n;
 for(i=0;i<8192;i++)entries[i].seen=0;
 for(i=0;i<n;i++){void *u=v[i];if(!u||I(u,0x6c)<=0)continue;
  e=obtain(u);if(!e)continue;e->seen=1;
  {WawInfantryShieldConfig c=config(u);
   shield_debug[3]=c.enabled;shield_debug[4]=c.trigger_percent;shield_debug[5]=c.capacity;shield_debug[6]=I(u,0x6c);
   waw_shield_try_activate(&e->state,&c,I(u,0x6c),I(P(u,0x6c0),0xa0));}
  shield_debug[7]=e->state.remaining;
  visual(e);}
 for(i=0;i<8192;i++){e=&entries[i];if(e->unit&&!e->seen){kill_anim(e);e->unit=0;}}
}
extern "C" __declspec(naked) void damage_hook(void){__asm{
 pushad
 movzx eax,bl
 push eax
 push edi
 push esi
 call absorb
 add esp,12
 popad
 mov ecx,dword ptr [edi]
 test ecx,ecx
 jnz nonzero
 push 05f545ch
 ret
 nonzero: push 05f5468h
 ret
}}
extern "C" __declspec(naked) void after_hook(void){__asm{
 pushad
 push esi
 call after_damage
 add esp,4
 popad
 mov eax,dword ptr [esi+06ch]
 mov edi,dword ptr [esp+034h]
 push 05f55f5h
 ret
}}
extern "C" __declspec(naked) void frame_hook(void){__asm{
 pushfd
 pushad
 call tick
 popad
 popfd
 sub esp,028h
 mov edx,dword ptr ds:[0abcd40h]
 push 055afb9h
 ret
}}
