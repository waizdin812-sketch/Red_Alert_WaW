/* Experimental same-object E1/SHK deployment conversion for NPSE 359. */
typedef unsigned int U;
typedef unsigned char B;
#define P(p,o) (*(void**)((B*)(p)+(o)))
#define I(p,o) (*(int*)((B*)(p)+(o)))
#define BYTE(p,o) (*((B*)(p)+(o)))
static U hash(const char*s){U h=2166136261u;while(*s){B c=(B)*s++;if(c>='a'&&c<='z')c-=32;h=(h^c)*16777619u;}return h;}
static void __cdecl load_config(void*t,void*ini){char dest[32];dest[0]=0;((int(__thiscall*)(void*,const char*,const char*,const char*,char*,U))0x528a10)(ini,(const char*)t+0x24,"MobileDeploy.TransformTo","",dest,32);dest[31]=0;I(t,0xecc)=dest[0]?(int)hash(dest):0;}
static int __cdecl toggle(void*u){
 void*from=P(u,0x6c0),*to=0,*h=P(u,0x21c);int i,n=*(int*)0xa8e358,hp=I(u,0x6c),max=I(from,0xa0);U dest=(U)I(from,0xecc);
 if(!dest)return 0;
 if(n<0||n>8192||hp<=0||max<=0)return 0;
 for(i=0;i<n;i++){void*t=(*(void***)0xa8e34c)[i];if(t&&hash((const char*)t+0x24)==dest){to=t;break;}}
 if(!to||!h||I(to,0xa0)<=0)return 0;
 ((void(__thiscall*)(void*,void*,B))0x5025f0)(h,u,0);
 ((void(__thiscall*)(void*,void*))0x4ff550)(h,u);
 P(u,0x6c0)=to;I(u,0x6c)=hp*I(to,0xa0)/max;if(I(u,0x6c)<1)I(u,0x6c)=1;
 I(u,0x6c4)=-1;BYTE(u,0x6e4)=0;
 ((void(__thiscall*)(void*,void*))0x4ff700)(h,u);
 ((void(__thiscall*)(void*,void*,B))0x502a80)(h,u,0);
 ((B(__thiscall*)(void*,int,B,B))(*(U*)(*(U*)u+0x558)))(u,0,1,0);
 ((void(__thiscall*)(void*,int))(*(U*)(*(U*)u+0x1f0)))(u,5);
 return 1;
}
extern "C" __declspec(naked) void type_constructor_hook(void){__asm{
 mov dword ptr [esi+0ecch],0
 mov dword ptr [esi+0df8h],0ffffffffh
 push 05236bdh
 ret
}}
extern "C" __declspec(naked) void config_hook(void){__asm{
 pushad
 mov eax,dword ptr [esp+0f0h]
 push eax
 push esi
 call load_config
 add esp,8
 popad
 mov al,1
 pop edi
 pop esi
 pop ebp
 push 0524744h
 ret
}}
extern "C" __declspec(naked) void deploy_hook(void){__asm{
 push ecx
 push ecx
 call toggle
 add esp,4
 pop ecx
 test eax,eax
 jz original
 ret
 original:
 push ecx
 push ebx
 push esi
 mov esi,ecx
 push 051f6e5h
 ret
}}
