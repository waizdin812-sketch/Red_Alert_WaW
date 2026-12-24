/* Per-house effective limits. No global type mutation or saved pointers. */
typedef unsigned char B;
#define I(p,o) (*(int *)((B *)(p)+(o)))
#define P(p,o) (*(void **)((B *)(p)+(o)))
#define BYTE(p,o) (*((B *)(p)+(o)))
typedef int (__thiscall *ReadInt)(void *,const char *,const char *,int);
__declspec(dllexport) int effective_limit(void *type,void *house) {
 int base=I(type,0x3b8),sum=0,n,i,j;void *ini;void **buildings;
 char key[64];const char *prefix="BuildLimitBonus.";
 if(base<=0 || !house)return base;
 ini=*(void **)0x887048;if(!ini)return base;
 for(i=0;prefix[i];i++)key[i]=prefix[i];
 for(j=0;j<24 && ((char *)type)[0x24+j];j++)key[i+j]=((char *)type)[0x24+j];
 if(j==24 && ((char *)type)[0x24+j])return base;key[i+j]=0;
 n=I(house,0x78);buildings=(void **)P(house,0x6c);
 if(n<0 || n>100000 || !buildings)return base;
 for(i=0;i<n;i++){
  void *b=buildings[i],*bt;int bonus;
  if(!b || P(b,0x21c)!=house || !BYTE(b,0x90) || BYTE(b,0x81) || I(b,0x6c)<=0)continue;
  if(I(b,0xac)==18 || I(b,0xac)==19)continue;
  bt=P(b,0x520);if(!bt)continue;
  bonus=((ReadInt)0x5276d0)(ini,(char *)bt+0x24,key,0);
  if(bonus<=0)continue;
  if(bonus>0x7fffffff-base-sum)return 0x7fffffff;
  sum+=bonus;
 }
 return base+sum;
}
