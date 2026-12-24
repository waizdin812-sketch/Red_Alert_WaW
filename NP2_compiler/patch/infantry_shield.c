/* NPSE 359 prototype. Install only in the isolated fixture until verified. */
static void __cdecl load_type(void *type,void *ini);
extern "C" __declspec(naked) void config_hook(void){__asm{
 pushad
 mov eax,dword ptr [esp+0f0h]
 push eax
 push esi
 call load_type
 add esp,8
 popad
 mov ecx,esi
 mov eax,0523d00h
 call eax
 push 052473fh
 ret
}}
#include "infantry_shield_core.h"
typedef unsigned int U;
typedef unsigned char B;
#define I(p,o) (*(int*)((B*)(p)+(o)))
#define P(p,o) (*(void**)((B*)(p)+(o)))
#define SLOT(p,o) (*(U*)(*(U*)(p)+(o)))
typedef struct Entry {void *unit; int id; WawInfantryShieldState state; void *anim; int seen;} Entry;
static Entry entries[8192];
typedef struct TypeConfig {void *type; WawInfantryShieldConfig value; char animation[32];} TypeConfig;
static TypeConfig type_configs[8192];
static int last_frame = -1;
static void *loading_ini;
extern "C" __declspec(dllexport) int shield_debug[8];
int shield_debug[8];

static Entry *obtain(void *u);
static int same(const char *a,const char *b){while(*a&&*a==*b){a++;b++;}return *a==*b;}

/* Versioned state travels with each infantry in the game save stream. */
static int __cdecl stream_state(void *unit,void *stream,int loading){
 U record[4]={0x53485731,1,0,0},done=0;int result;Entry *e;
 if(!stream||!unit)return -1;
 e=obtain(unit);if(!e)return -1;
 if(!loading){record[2]=(U)e->state.activated;record[3]=(U)e->state.remaining;}
 result=((int(__stdcall*)(void*,void*,U,U*))SLOT(stream,loading?0x0c:0x10))(stream,record,sizeof(record),&done);
 if(result<0||done!=sizeof(record))return (int)0x80004005;
 if(loading){
  if(record[0]!=0x53485731||record[1]!=1||record[2]>1||record[3]>0x7fffffff)return (int)0x80004005;
  e->state.activated=(int)record[2];e->state.remaining=(int)record[3];e->anim=0;last_frame=-1;
 }return 0;
}
extern "C" __declspec(naked) void save_hook(void){__asm{
 mov eax,dword ptr [esp+0ch]
 mov ecx,dword ptr [esp+8]
 mov edx,dword ptr [esp+4]
 push eax
 push ecx
 push edx
 mov eax,04db690h
 call eax
 test eax,eax
 js finished
 pushad
 push 0
 mov eax,dword ptr [esp+02ch]
 push eax
 mov eax,dword ptr [esp+02ch]
 push eax
 call stream_state
 add esp,12
 mov dword ptr [esp+01ch],eax
 popad
 finished: ret 0ch
}}
extern "C" __declspec(naked) void load_hook(void){__asm{
 test eax,eax
 js load_finished
 pushad
 push 1
 mov eax,dword ptr [esp+038h]
 push eax
 lea eax,dword ptr [esi-051ch]
 push eax
 call stream_state
 add esp,12
 mov dword ptr [esp+01ch],eax
 popad
 load_finished:
 pop edi
 pop esi
 pop ebx
 ret 8
}}
/* Read the engine's loaded rules database (including MIX rules and map
 * overrides). Never open a loose rules/art file or a launcher-side config. */
static void read_text(void *type,const char *key,const char *fallback,char *out){
 void *ini=loading_ini;out[0]=0;
 if(ini)((int(__thiscall*)(void*,const char*,const char*,const char*,char*,U))0x528a10)(ini,(char*)type+0x24,key,fallback,out,32);
 out[31]=0;
}
static int read_section_int(const char *section,const char *key,int fallback){
 char s[32];int n=0,i=0,negative=0;void *ini=loading_ini;
 if(!ini)return fallback;
 ((int(__thiscall*)(void*,const char*,const char*,const char*,char*,U))0x528a10)(ini,section,key,"",s,32);s[31]=0;
 if(!s[0])return fallback;
 if(s[0]=='-'){negative=1;i++;}
 for(;s[i];i++){if(s[i]<'0'||s[i]>'9'||n>1000000)return fallback;n=n*10+s[i]-'0';}
 return negative?-n:n;
}
static int read_int(void *type,const char *key,int fallback){
 return read_section_int((char*)type+0x24,key,read_section_int("General",key,fallback));
}
static int read_shield_bool(void *type,int fallback){
 char value[32];int i;const char *section=(char*)type+0x24;
 if(!loading_ini)return fallback;
 /* Prefer the unit section over General, and flat keys over legacy keys. */
 for(i=0;i<4;i++){
  ((int(__thiscall*)(void*,const char*,const char*,const char*,char*,U))0x528a10)(
   loading_ini,i<2?section:"General",i%2?"InfantryShield.Enabled":"InfantryShield","",value,32);
  value[31]=0;
  if(value[0])return waw_shield_parse_bool(value,fallback);
 }
 return fallback;
}
static int read_shield_int(void *type,const char *key,const char *legacy,int fallback){
 int general=read_section_int("General",key,read_section_int("General",legacy,fallback));
 return read_section_int((char*)type+0x24,key,read_section_int((char*)type+0x24,legacy,general));
}
static WawInfantryShieldConfig config(void *u){
 WawInfantryShieldConfig c;void *t=P(u,0x6c0);int i;
 for(i=0;i<8192;i++){if(type_configs[i].type==t)return type_configs[i].value;if(!type_configs[i].type)break;}
 c.enabled=read_shield_bool(t,0);
 c.trigger_percent=read_shield_int(t,"InfantryShieldPercent","InfantryShield.TriggerPercent",40);
 c.capacity=read_shield_int(t,"InfantryShieldCapacity","InfantryShield.Capacity",100);
 if(i<8192){type_configs[i].type=t;type_configs[i].value=c;
 read_text(t,"InfantryShield.Animation","WAWSHLD",type_configs[i].animation);
 {char name[32];int j;read_text(t,"InfantryShieldAnimation",type_configs[i].animation,name);for(j=0;j<32;j++)type_configs[i].animation[j]=name[j];}}
 return c;
}
static void __cdecl load_type(void *type,void *ini){
 int i;void *fake[433];loading_ini=ini;
 for(i=0;i<8192;i++)if(type_configs[i].type==type){
  TypeConfig *t=&type_configs[i];
  t->value.enabled=read_shield_bool(type,t->value.enabled);
  t->value.trigger_percent=read_shield_int(type,"InfantryShieldPercent","InfantryShield.TriggerPercent",t->value.trigger_percent);
  t->value.capacity=read_shield_int(type,"InfantryShieldCapacity","InfantryShield.Capacity",t->value.capacity);
  {char name[32];int j;read_text(type,"InfantryShield.Animation",t->animation,name);for(j=0;j<32;j++)t->animation[j]=name[j];}
  {char name[32];int j;read_text(type,"InfantryShieldAnimation",t->animation,name);for(j=0;j<32;j++)t->animation[j]=name[j];}
  loading_ini=0;return;
 }
 fake[432]=type;config(fake);loading_ini=0;
}
static Entry *find(void *u){
 U start=((U)u>>4)&8191;int i,id=I(u,0x10);
 for(i=0;i<8192;i++){Entry *e=&entries[(start+i)&8191];
  if(!e->unit)return 0;
  if(e->unit==u&&e->id==id)return e;
 }return 0;
}
static Entry *obtain(void *u){
 Entry *e=find(u);U start=((U)u>>4)&8191;int i; if(e)return e;
 for(i=0;i<8192;i++){e=&entries[(start+i)&8191];if(!e->unit||e->unit==(void*)1){
 e->unit=u;e->id=I(u,0x10);e->anim=0;e->seen=0;waw_shield_init(&e->state);return e;}}return 0;
}
static int anim_alive(void *a){int i,n=*(int*)0xa8e9b8;void **v=*(void***)0xa8e9ac;
 if(!a||n<0||n>100000)return 0;for(i=0;i<n;i++)if(v[i]==a)return 1;return 0;}
static void kill_anim(Entry *e){if(anim_alive(e->anim)&&P(e->anim,0xcc)==e->unit)((void(__thiscall*)(void*))SLOT(e->anim,0xf8))(e->anim);e->anim=0;}
static void *anim_type(void *unit){int i,j,n=*(int*)0x8b4160;void **v=*(void***)0x8b4154;const char *name=0;
 for(j=0;j<8192;j++)if(type_configs[j].type==P(unit,0x6c0)){name=type_configs[j].animation;break;}
 if(!name||!name[0]||n<0||n>20000)return 0;
 for(i=0;i<n;i++)if(same((char*)v[i]+0x24,name))return v[i];return 0;}
static void visual(Entry *e){void *a,*t;if(e->state.remaining<=0){kill_anim(e);return;}
 if(anim_alive(e->anim)&&P(e->anim,0xcc)==e->unit)return;e->anim=0;t=anim_type(e->unit);if(!t)return;
 {int i,n=*(int*)0xa8e9b8;void **v=*(void***)0xa8e9ac;
  for(i=0;i<n;i++)if(P(v[i],0xcc)==e->unit&&P(v[i],0xc8)==t){e->anim=v[i];return;}}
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
 if(f==last_frame)return;
 if(f<last_frame){for(i=0;i<8192;i++){entries[i].unit=0;entries[i].anim=0;}}
 last_frame=f;n=*(int*)0xa83df8;v=*(void***)0xa83dec;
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
 for(i=0;i<8192;i++){e=&entries[i];if(e->unit&&e->unit!=(void*)1&&!e->seen){kill_anim(e);e->unit=(void*)1;}}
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
