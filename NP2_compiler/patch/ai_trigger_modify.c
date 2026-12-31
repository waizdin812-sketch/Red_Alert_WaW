/* Ground combat and the native AITrigger lottery for NPSE #359.
 * Never touch house inventories, script definitions or the RNG stream. */
typedef unsigned int U;
typedef unsigned char B;
#define I(p,o) (*(int*)((B*)(p)+(o)))
#define P(p,o) (*(void**)((B*)(p)+(o)))
#define BYTE(p,o) (*((B*)(p)+(o)))
enum { STATE_COUNT=8192, PROBES=48 };
typedef struct {int id, seen, hp, hit, until, cooldown, teamid, rally;
 // A rally and a tactical detour are mutually exclusive.
 union { struct {int rx,ry;}; struct {int routeX,routeY;}; };
 int tactical, tactuntil, tactnext, kiteid, kiteuntil, pursuit, avoided, retry;
 int jam_sample,jam_path,jam_x,jam_y,jam_anchor_x,jam_anchor_y;
 unsigned short lastDistance,lastSample;
 int jam_until;
 unsigned short jam_elapsed;
 B jam_orders,jam_mission;
 int airLockOnly,airCheck,waveRetry,waveStamp,waveEnemy;
 int owner,previousTarget,avoidUntil,changedAt,pursuitStart,approachX,approachY;
 int kiteAfter,issuedAt,flankCount,flankStartX,flankStartY,flankStart;
 int routeAdvanced;
 int probeAt,probeX,probeY,probeEnemy,probeHp,resetUntil,stuck;
 int aid,aidUntil,aidNext,aidRole,aidReached,aidX,aidY,aidHomeX,aidHomeY;
 int returnUntil,originMission,watchAt;
 int aidProgress,aidLastX,aidLastY,aidBlocked,aidGroup,aidTries;
 int guardTarget,guardSince,guardNext,guardLast,challenged;
 int haltedId,haltedAt,haltAfter;
 int burstAt,burstX,burstY,burstShot,burst,settleUntil,burstFirst,burstSecond;
 int contact,contactFrame,contactX,contactY,chaseReturn;
 int verified,verifiedUntil,nativeBefore,nativeUntil,nextGuardScan;
 int jamTargetId,jamDestinationId,jamDestinationCell;
 void *unit,*cell,*oldteam,*waypoint,*moveGoal,*jam_last_target,*jam_last_destination;
 int airFailures,airPause,airHelpUntil,homeTarget,homeUntil,priorGoal;
 int marchX,marchY,marchHouse,marchNext,marchEnd,marchOld,marchMission;
 int loadNext,fortMission,fortNext,marchArrived;
} State;
static State states[STATE_COUNT];
static int previous_frame;
extern "C" int defense_stats[8];
int defense_stats[8]; // build requests by factory, boarding, approach, firing band
extern "C" int stats[8];
int stats[8]; /* checks, retreats, resumed, blocked, active, candidates, frame, magic */
extern "C" int regroup_stats[8];
int regroup_stats[8]; /* scans, elongated, no clearing, waits, released, combat skipped */
extern "C" int target_stats[8];
int target_stats[8]; /* scans, switched, enforced, invalidated, no candidate */
extern "C" int kite_stats[8];
int kite_stats[8]; /* checks, halted, retreats, resumed, blocked, no advantage */
extern "C" int jam_stats[8];
int jam_stats[8]; /* samples, triggered, restored, no route, active, order changes */
extern "C" volatile int jam_enabled;
volatile int jam_enabled=0;
extern "C" int strategy_stats[42],order_stats[32],audit[24];
int strategy_stats[42],order_stats[32],audit[24];
static void zeroBlock(void *p,int size) {
    volatile B *d=(volatile B*)p;
    for(int i=0;i<size;++i) d[i]=0;
}
static int clamp(int a,int lo,int hi){return a<lo?lo:(a>hi?hi:a);}
#define VT(u,o) (*(U*)(*(U*)(u)+(o)))
#include "ai_strategy_index.h"
static int absn(int a){return a<0?-a:a;}
static int dist(void*a,void*b){return absn(I(a,0x9c)-I(b,0x9c))+absn(I(a,0xa0)-I(b,0xa0));}
static void* unit_type(void*u){return ((void*(__thiscall*)(void*))(*(U*)(*(U*)u+0x84)))(u);}
// A factory controls the vehicle through IsTether while its doors open
// and during the initial move, which legitimately has no Destination.
// Let the native controller finish before considering tactical orders.
static int attachedVehicle(void *u) {
 return P(u,0)==(void*)0x7f5c70 && BYTE(u,0x418);
}
static int openCarrier(void *u){
 if(!u)return 0;
 void *t=unit_type(u);
 return t && BYTE(t,0x5e4) && I(t,0x5e0)>0;
}
static int eligible(void*u,void*h) {
 void*t;int category;
 if(!u||(P(u,0)!=(void*)0x7f5c70&&P(u,0)!=(void*)0x7eb058)||!BYTE(u,0x90)||I(u,0x6c)<=0||P(u,0x21c)!=h)return 0;
 t=unit_type(u);if(!t||I(t,0xa0)<=0||BYTE(t,0xcce))return 0;
 category=I(t,0x3bc);
 if(P(u,0)==(void*)0x7eb058||(category>=3&&category<=6))return 1;
 // Armed support vehicles and transports include FV (Category=Transport).
 if(I(u,0x114)>0 && openCarrier(u))return 1;
 if(category==7||category==8){
  for(int i=0;i<2;i++){
   void*w=((void*(__thiscall*)(void*,int))(*(U*)(*(U*)u+0x3f8)))(u,i);
   if(w&&P(w,0)&&I(P(w,0),0xa4)>0)return 1;
  }
 }
 return 0;
}
static State* state(void*u,int f,int create=1) {
 int id=I(u,0x10), house=houseIndex(P(u,0x21c));
 U slot=((U)id*2654435761u)>>19;
 State *freeSlot=0;
 for(int k=0;k<PROBES;k++){
  State*s=states+((slot+k)&(STATE_COUNT-1));
  if(s->unit==u&&s->id==id&&s->owner==house){
   if(create)s->seen=f;
   return s;
  }
  if(!s->unit){if(!freeSlot)freeSlot=s;break;}
  if(f-s->seen>900&&!freeSlot)freeSlot=s;
 }
 if(!create)return 0;
 if(!freeSlot){order_stats[1]++;return 0;}
 State*s=freeSlot;
 zeroBlock(s,sizeof(State));
 s->unit=u;s->id=id;s->seen=f;s->owner=house;s->hp=I(u,0x6c);s->hit=-1000;
 s->jam_sample=f;s->jam_x=I(u,0x9c);s->jam_y=I(u,0xa0);
 s->jam_anchor_x=s->jam_x;s->jam_anchor_y=s->jam_y;
 s->jam_mission=(B)I(u,0xac);s->jam_last_target=P(u,0x2b4);s->jam_last_destination=P(u,0x5a4);
 return s;
}
static void mission(void*u,int m){((void(__thiscall*)(void*,int))(*(U*)(*(U*)u+0x1f0)))(u,m);}
static volatile int settingTarget;
static void target(void*u,void*t){
 if(P(u,0x2b4)==t)return;
 settingTarget++;
 ((void(__thiscall*)(void*,void*))VT(u,0x3c8))(u,t);
 settingTarget--;
}
static void destination(void*u,void*c){((void(__thiscall*)(void*,void*,int))(*(U*)(*(U*)u+0x480)))(u,c,1);}
static void* cellat(int x,int y,int z){int xyz[3];xyz[0]=x;xyz[1]=y;xyz[2]=z;return ((void*(__thiscall*)(void*,int*))0x565730)((void*)0x87f7e8,xyz);}
static int pass(void*u,void*c){int v;if(!c)return 0;v=((int(__thiscall*)(void*,void*,int,int,void*,int))(*(U*)(*(U*)u+0x1ac)))(u,c,-1,-1,0,0);return v==0||v==2;}
/* The target category mask must include airborne infantry and aircraft.
 * Keep the engine's visibility, disguise and weapon legality checks. */
static int air(void*u){return ((B(__thiscall*)(void*))VT(u,0x54))(u)!=0;}
static int hostile(void*h,void*v){
 void*owner=P(v,0x21c);
 return owner&&owner!=h&&P(owner,0x34)&&!BYTE(P(owner,0x34),0x1a6)&&!((B(__thiscall*)(void*,int))0x4f9a10)(h,I(owner,0x30));
}
static int allowed(void*u,void*v,void*h){
 int threat=0;
 return hostile(h,v)&&((B(__thiscall*)(void*,int,int,int,void*,int*,int,void*))0x6f7ca0)
    (u,0xbc,-1,32768,v,&threat,-1,(B*)u+0x9c);
}
struct Shot { int slot,range,minrange,power,efficiency; void *shooter; };
// A staged weapon has a ground/air pair for each stage. Inspect only
// configured stages. Passenger weapons on an IFV are not firing stages.
static int stageSlots(void *type) {
 if (!BYTE(type,0xcd5)) return 2;
 int stages=I(type,0xcd8), slots=I(type,0x80c);
 if (stages<2 || stages>6 || slots<stages*2 || slots>18) return 2;
 return stages*2;
}
static int damageAgainst(void *gun, int armor, int raw) {
 void *wh=P(gun,0xac);
 if(!wh || (U)armor>=256 || (armor>10 && !P(wh,0x1fc)))return 0;
 return ((int(__fastcall*)(int,void*,int,int))0x489180)(raw,wh,armor,0);
}
static int singleShot(void*u,void*v,Shot*out){
 int w=((int(__thiscall*)(void*,void*))VT(u,0x2e4))(u,v);
 if(w<0||w>=18)return 0;
 void*slot=((void*(__thiscall*)(void*,int))VT(u,0x3f8))(u,w);
 void*gun=slot?P(slot,0):0;
 if(!gun||I(gun,0xa4)<=0||!P(gun,0xac)||!P(gun,0xa0))return 0;
 int flying=air(v);
 if(!BYTE(P(gun,0xa0),flying?0x2a4:0x2a5))return 0;
 int armor=I(unit_type(v),0x9c);
 // Native GetTotalDamage includes NP2's extended armor table.
 int hit=damageAgainst(gun,armor,I(gun,0xa4));
 // A one-point spin-up round can round to zero even though the gun is
 // preparing a live missile or shell. Keep the CURRENT slot/range and
 // require both a legal warm-up and a damaging later stage of this lane.
 if(hit==0 && I(gun,0xa4)==1){
  int n=stageSlots(unit_type(u));
  if(w+2<n && damageAgainst(gun,armor,100)>0){
   for(int i=w+2;i<n;i+=2){
    void *later=((void*(__thiscall*)(void*,int))VT(u,0x3f8))(u,i);
    void *weapon=later?P(later,0):0;
    if(!weapon || I(weapon,0xa4)<=0 || !P(weapon,0xa0) ||
       !BYTE(P(weapon,0xa0),flying?0x2a4:0x2a5))continue;
    if(damageAgainst(weapon,armor,I(weapon,0xa4))>0){
     hit=1;order_stats[24]++;break;
    }
   }
  }
 }
 if(hit<=0)return 0;
 out->shooter=u;out->slot=w;
 out->efficiency=clamp(hit,1,1000000)*100/clamp(I(gun,0xa4),1,1000000);
 out->range=((int(__thiscall*)(void*,int))VT(u,0x168))(u,w);
 if(flying)out->range+=I(unit_type(u),0x68c);
 out->minrange=I(gun,0xb8);
 int salvo=clamp(hit,1,100000)*clamp(I(gun,0x9c),1,64);
 out->power=clamp(salvo*32/clamp(I(gun,0xb0),1,3600),1,1000000);
 return out->range>0&&out->range<=32768;
}
static int fireError(void*u,void*v,Shot*out) {
 u=out->shooter;
 return ((int(__thiscall*)(void*,void*,int,int))VT(u,0x3c0))(u,v,out->slot,1);
}
static int legalFire(int e) {
 return e>=0&&e!=1&&e!=5&&e!=6&&e!=9;
}
static int specialMission(void *u);
#include "ai_strategy_fire.h"
static int canattack(void*u,void*v,void*h,Shot*out){
 return hostile(h,v) && shot(u,v,out) && (out->shooter!=u || allowed(u,v,h)) && legalFire(fireError(u,v,out));
}
static int distance2(int x,int y,void*v){
 int dx=(x-I(v,0x9c))/16,dy=(y-I(v,0xa0))/16;
 return dx*dx+dy*dy;
}
static int radius2(int r){int d=clamp(r,0,32768)/16;return d*d;}
static int nearby(void*u,void*v,void*h){
 return v&&v!=u&&BYTE(v,0x90)&&!BYTE(v,0x81)&&I(v,0x6c)>0&&
        dist(u,v)<8192&&hostile(h,v);
}
// Threats that cannot be shot (notably aircraft) must still be avoidable.
// Never issue an attack without the stricter native check in canattack.
static int visible(void*v,void*h){
 int hidden=0;
 if(((B(__thiscall*)(void*,int*))VT(v,0x324))(v,&hidden))return 1;
 return hidden==1&&((B(__thiscall*)(void*,void*))VT(v,0x32c))(v,h)!=0;
}
extern "C" int combat_stats[12];
int combat_stats[12]; // air, ground, bypass air/ground, blocked, advantage, short,
                      // interrupts, predictive retreats, retained locks, replans, special skips
static int specialMission(void*u){
 if(((B(__thiscall*)(void*))VT(u,0x330))(u))return 1; // IsEngineer
 void*slot=((void*(__thiscall*)(void*,int))VT(u,0x3f8))(u,0);
 return slot&&P(slot,0)&&BYTE(P(slot,0),0x144); // primary weapon Suicide
}
#include "ai_strategy.h"
static int safer(void*u,void*h,int x,int y){
 Neighbors region(I(u,0x9c),I(u,0xa0),8192);
 while(void*v=region.take()){
  Shot b;
  if(!nearby(u,v,h)||!visible(v,h))continue;
  int after=distance2(x,y,v);
  if(after>=distance2(I(u,0x9c),I(u,0xa0),v)||!shot(v,u,&b))continue;
  if(after<radius2(b.range+128))return 0;
 }
 return 1;
}
static void haltfire(void*u,void*v,State *s,int f){
 // A fresh native move must not run through an established firing line.
 // Debounce the costly Stop call, never the cancellation of renewed movement.
 int repeat=s->haltedId==I(v,0x10) && f<s->haltAfter;
 if(!repeat){s->haltedId=I(v,0x10);s->haltedAt=f;s->haltAfter=f+12;}
 if(P(u,0x5a4)){
  destination(u,0);
  if(!repeat)((B(__thiscall*)(void*))VT(u,0x500))(u);
 }
 if(I(u,0xac)!=1)mission(u,1);
 if(P(u,0x2b4)!=v)target(u,v);
 kite_stats[1]++;
}
// A weaponless hull drops its own target during native Attack. Its passengers
// keep independent targets, so range control must also follow their contact.
static void *passengerContact(void *u,void *h){
 if(!I(u,0x114)||!openCarrier(u))return 0;
 void *p=P(u,0x118),*best=0;
 int value=0;
 for(int i=0;p && i<clamp(I(u,0x114),0,64);i++,p=P(p,0x30)){
    if(P(p,0x11c)!=u)break;
    if(!BYTE(p,0x90)||I(p,0x6c)<=0)continue;
    void *v=P(p,0x2b4);Shot g;
    if(live(v)&&hostile(h,v)&&visible(v,h)&&singleShot(p,v,&g)&&
       g.power>value && legalFire(fireError(p,v,&g))){value=g.power;best=v;}
 }
 return best;
}
static int kite(void*u,void*h,State*s,int f,void *focus=0){
 void*v=s->kiteuntil?byid(s->kiteid):focus?focus:P(u,0x2b4);
 Shot own,enemy;
 int guarding=I(u,0xac)==5;
 if(!focus&&!s->kiteuntil&&!guarding&&I(u,0xac)!=1&&I(u,0xac)!=15&&I(u,0xac)!=2)return 0;
 if(!live(v)||!canattack(u,v,h,&own)){
  if(s->kiteuntil){s->kiteuntil=0;destination(u,0);mission(u,15);}
  return 0;
 }
 if(own.range<384){s->kiteuntil=0;return 0;}
 int r=shot(v,u,&enemy)?enemy.range:0;
 int x=I(u,0x9c),y=I(u,0xa0),d=distance2(x,y,v);
 int advantage=r>0&&own.range>r+64;
 // Leave roughly a cell of tolerance on long guns. Keep a distinct
 // re-entry band so a stationary target cannot cause endless short moves.
 int preferred=(air(v)||own.range>=8*256)?own.range*8/9:own.range*5/6;
 int safe=advantage?clamp(preferred,r+32,own.range-32):0;
 // Approximate radial distance in integer leptons. Predict relative closing
 // over the next 12 frames, never projecting past the usable firing band.
 int ax=absn(x-I(v,0x9c)),ay=absn(y-I(v,0xa0));
 int radial=clamp(ax>ay?ax+ay*3/8:ay+ax*3/8,0,65535);
 int dt=(unsigned short)(f-s->lastSample),lead=0;
 if(advantage&&s->kiteid==I(v,0x10)&&dt>0&&dt<=12&&s->lastDistance>radial)
  lead=clamp((s->lastDistance-radial)*12/dt,0,clamp(own.range-safe-64,0,640));
 s->kiteid=I(v,0x10);s->lastSample=(unsigned short)f;s->lastDistance=(unsigned short)radial;
 if(s->kiteuntil){
  if(P(u,0x2b4)&&P(u,0x2b4)!=v){
   s->kiteuntil=0;s->kiteAfter=f+96;return 0;
  }
  int release=clamp(safe+lead,0,own.range-32);
  if(release<own.minrange+64)release=own.minrange+64;
  int ready=I(own.shooter,0x2ec)>=0 && I(own.shooter,0x2f4)>0 && f-I(own.shooter,0x2ec)>=I(own.shooter,0x2f4) && f-I(own.shooter,0x2ec)-I(own.shooter,0x2f4)<64;
  if(f<s->kiteuntil&&(!ready || d<radius2(own.minrange))&&d<radius2(release)&&P(u,0x5a4))return 1;
  s->kiteuntil=0;s->kiteAfter=f+24;mission(u,1);target(u,v);destination(u,0);kite_stats[3]++;
 }
 kite_stats[0]++;
 int inRange=nativeRange(u,v,own);
 if(inRange){
  int id=I(v,0x10);
  if(s->verified!=id || (s->verifiedUntil && f>=s->verifiedUntil+48)) {
   s->verified=id;s->verifiedUntil=f+56;
  }
 } else {s->verified=0;s->verifiedUntil=0;}
 if(advantage)combat_stats[5]++;else combat_stats[6]++;
 // No running away from an enemy with equal or longer reach. Only make
 // room for a genuine minimum range or to restore a usable standoff band.
 // Give a newly acquired, unthreatened target a short firing window.
 // Never cancel an ongoing salvo (CurrentBurstIndex).
 if(inRange && s->aid==I(v,0x10))checkArrival(u,h,v,own,s,f);
 // A slow hull may spend the first 36 frames braking and turning.
 // Use the live rearm timer, not the nominal ROF or a fixed long retreat.
 int elapsed=f-I(own.shooter,0x2ec);
 int reload=elapsed>=0 && I(own.shooter,0x2ec)>=0?clamp(I(own.shooter,0x2f4)-elapsed,0,96):0;
 // After a real shot reserve time to reacquire and fire. Otherwise
 // short retreat cycles can keep resetting the turret throughout a duel.
 int fireWindow=inRange && !reload && I(own.shooter,0x2f4)>0 && I(own.shooter,0x2ec)>=0 &&
                elapsed>=0 && elapsed-I(own.shooter,0x2f4)<64;
 int opening=reload==0 && (s->guardTarget!=I(v,0x10) || f-s->guardSince<12) && d>radius2(r+96);
 if(f>=s->settleUntil && f>=s->kiteAfter && I(u,0x3b8)==0 && I(own.shooter,0x3b8)==0 && ((advantage&&!opening&&!fireWindow&&d<radius2(safe+lead))||(own.minrange>0&&d<radius2(own.minrange)))){
  int dx=x-I(v,0x9c),dy=y-I(v,0xa0);
  int scale=clamp(absn(dx)>absn(dy)?absn(dx):absn(dy),1,32768);
  if(!dx&&!dy){dx=1;scale=1;}
  // Score the actual cell centers, including diagonal moves. Only check
  // path safety for a candidate that would improve our firing position.
  int ideal=radius2(own.range-96),best=2147483647;
  void *choice=0;
  for(int i=0;i<9;i++){
   int side=(i%3==0?0:(i%3==1?256:-256)),step=768-(i/3)*256;
   int cx=x+(dx*step-dy*side)/scale,cy=y+(dy*step+dx*side)/scale;
   cx=(cx&~255)+128;cy=(cy&~255)+128;
   int next=distance2(cx,cy,v),score=absn(next-ideal)+(side?128:0);
   if(next<=d||next>radius2(own.range-32)||score>=best)continue;
   void*c=cellat(cx,cy,I(u,0xa4));
   if(!pass(u,c)||!safer(u,h,cx,cy))continue;
   choice=c;best=score;
  }
  if(choice){
   if(lead&&d>=radius2(safe))combat_stats[8]++;
   s->kiteuntil=f+clamp(reload-4,36,84);target(u,0);mission(u,2);destination(u,choice);
   kite_stats[2]++;return 1;
  }
  s->kiteAfter=f+12;kite_stats[4]++;
 }
 if(inRange && own.shooter!=u){
  Shot hull;
  if(!singleShot(u,v,&hull) || !nativeRange(u,v,hull)){
   if(P(u,0x5a4))destination(u,0);
   if(I(u,0xac)!=5)mission(u,5);
   return 1;
  }
 }
 if(!guarding&&inRange){
  if(P(u,0x5a4)||I(u,0xac)!=1||P(u,0x2b4)!=v)haltfire(u,v,s,f);
  else order_stats[4]++;
  return 1;
 }
 return 0;
}
// Is v in the forward corridor, or close enough to fire across it?
static void goalXY(void*,int&,int&);
static int routeRisk(void*,int,int,int,int,int);
static int corridor(void*u,void*goal,void*v,int width){
 int gx,gy; goalXY(goal,gx,gy);
 int dx=(gx-I(u,0x9c))/32,dy=(gy-I(u,0xa0))/32;
 int vx=(I(v,0x9c)-I(u,0x9c))/32,vy=(I(v,0xa0)-I(u,0xa0))/32;
 int len=dx*dx+dy*dy,dot=vx*dx+vy*dy;
 if(!len||dot<0||dot>len)return 0;
 int ratio=dot*256/len;
 vx-=dx*ratio/256;vy-=dy*ratio/256;
 return vx*vx+vy*vy<=radius2(width)/4;
}
// Compare time to kill in both directions using nearby team members only.
// Hostile escorts that can reach the engagement add incoming fire.
static int wins(void*u,void*h,void*v,Shot own,void**guards,int count){
 void*t=P(u,0x5d4),*m=t?P(t,0x54):0;
 int hp=I(u,0x6c),power=own.power,back=0;Shot a;
 for(int j=0;m&&j<128;j++,m=P(m,0x5d8)){
  if(m==u||!eligible(m,h)||BYTE(m,0x81)||dist(u,m)>3072||!canattack(m,v,h,&a))continue;
  hp+=clamp(I(m,0x6c),1,1000000);power+=a.power;
 }
 for(int j=0;j<count;j++){
  void*q=guards[j];
  if(q==v||dist(v,q)>2048||!shot(q,u,&a))continue;
  if(distance2(I(v,0x9c),I(v,0xa0),q)<=radius2(a.range+256))back+=a.power;
 }
 if(shot(v,u,&a))back+=a.power;
 return (__int64)power*hp>=(__int64)back*I(v,0x6c);
}
// Evaluate both legs, not only the first sidestep. Otherwise the trip
// back to the original target cuts straight through the same weapon arc.
static int clearLeg(int x,int y,int dx,int dy,void*v,int radius){
 int start=distance2(x,y,v),limit=radius2(radius);
 if(start<limit)limit=start;
 int steps=clamp((absn(dx)+absn(dy))/192,1,96);
 for(int j=1;j<=steps;j++){
  if(distance2(x+dx*j/steps,y+dy*j/steps,v)<limit)return 0;
 }
 return 1;
}
static void* flank(void*u,void*h,void*goal,void*v,int range,void*failed){
 int gx,gy;goalXY(goal,gx,gy);
 int x=I(u,0x9c),y=I(u,0xa0),dx=gx-x,dy=gy-y;
 int scale=absn(dx)>absn(dy)?absn(dx):absn(dy);
 if(!scale)return 0;
 int vx=I(v,0x9c)-x,vy=I(v,0xa0)-y;
 int sign=(vx*(dy/8)-vy*(dx/8)>=0)?1:-1;
 void *best=0;int cost=100000;
 if(failed)sign=-sign;
 for(int k=0;k<12;k++){
  int side=sign*((k&1)?-1:1)*clamp(range+1024+(k/2)*512,1024,6144);
  int ax=vx-dy*side/scale,ay=vy+dx*side/scale;
  int cx=x+ax,cy=y+ay;
  if(!clearLeg(x,y,ax,ay,v,range+640)||
     !clearLeg(cx,cy,dx-ax,dy-ay,v,range+640))continue;
  void*c=cellat(cx,cy,I(u,0xa4));
  if(c==failed||!pass(u,c)||!safer(u,h,cx,cy))continue;
  // Let native pathfinding handle minor obstacles, but reject a blocked approach.
  int clear=0;
  for(int j=1;j<=6;j++)if(pass(u,cellat(x+ax*j/7,y+ay*j/7,I(u,0xa4))))clear++;
  if(clear<4)continue;
  int risk=routeRisk(h,x,y,ax,ay,previous_frame)+
           routeRisk(h,cx,cy,clamp(dx-ax,-4096,4096),clamp(dy-ay,-4096,4096),previous_frame);
  if(risk<cost){
   if(best)strategy_stats[14]++;
   best=c;cost=risk;
   if(!cost)break;
  }
 }
 return best;
}
// Enemy damage from earlier waves informs both the initial side choice
// and independent route changes for units with a distant original order.
static void goalXY(void *goal,int &x,int &y) {
    if (kindOf(goal)==11) {
        int xyz[3];
        ((int*(__thiscall*)(void*,int*))VT(goal,0x48))(goal,xyz);
        x=xyz[0];y=xyz[1];
    } else {x=I(goal,0x9c);y=I(goal,0xa0);}
}
static int routeRisk(void *h,int x,int y,int dx,int dy,int f) {
    int cost=0;
    for (int j=1;j<=4;j++) cost+=danger(h,x+dx*j/4,y+dy*j/4,f);
    return cost;
}
static void *learnedTurn(void *u,void *h,void *goal,int f) {
    int x=I(u,0x9c),y=I(u,0xa0),gx,gy;
    goalXY(goal,gx,gy);
    int dx=gx-x,dy=gy-y;
    int scale=absn(dx)>absn(dy)?absn(dx):absn(dy);
    if (scale<4096) return 0;
    int ax=dx*3072/scale,ay=dy*3072/scale;
    int risk=routeRisk(h,x,y,ax,ay,f);
    if (risk<20) return 0;
    int cheapest=risk-12;
    void *best=0;
    for (int side=-1;side<=1;side+=2) {
        int tx=ax-ay*side,ty=ay+ax*side;
        int price=routeRisk(h,x,y,tx,ty,f);
        if (price>=cheapest) continue;
        void *c=cellat(x+tx,y+ty,I(u,0xa4));
        if (!pass(u,c) || !safer(u,h,x+tx,y+ty)) continue;
        cheapest=price;best=c;
    }
    return best;
}

// All locks use game frames. A shot must be allowed to complete even
// if the team assigns a slightly different focus while its gun rotates.
// The previous ID outlives a transient clear, but never holds a dead target.
static void observeLock(State *s,void *u,void *v,int f) {
    if (!live(v)) return;
    int id=I(v,0x10);
    int gap=f-s->guardLast;
    s->guardLast=f;
    if (id==s->guardTarget) return;
    int x=I(u,0x9c),y=I(u,0xa0),shotFrame=I(u,0x120);
    if (s->guardTarget && gap<=32) {
        order_stats[16]++;
        if (!s->burst || f-s->burstAt>96 ||
            absn(x-s->burstX)+absn(y-s->burstY)>=256 || shotFrame!=s->burstShot) {
            s->burstAt=f;s->burstX=x;s->burstY=y;s->burstShot=shotFrame;
            s->burst=0;
        }
        if (!s->burst) s->burstFirst=s->guardTarget;
        if (++s->burst==2) {
            s->burstSecond=s->guardTarget;
            // Two switches with no new shot and no displacement. Give
            // the gun a complete aiming interval; retries never extend it.
            s->settleUntil=f+120;
            order_stats[17]++;
        }
        if (s->burst==3) {
            order_stats[18]++;
            // Do not confuse a sequence of kills with an oscillating gun.
            // This telemetry never changes the action taken by a unit.
            int a=s->burstFirst,b=s->burstSecond,c=s->guardTarget;
            if (byid(a) && byid(b) && byid(c)) {
                order_stats[21]++;
                if (a==c || b==id || a==id) order_stats[22]++;
                if (a==c && b==id) order_stats[23]++;
            }
        }
    } else s->burst=0;
    int reversal=s->nativeBefore==id && f<s->nativeUntil;
    if (s->guardTarget) {
        s->nativeBefore=s->guardTarget;
        s->nativeUntil=f+144;
    }
    s->guardTarget=id;
    s->guardSince=f;
    s->guardNext=f+(reversal?120:64);
}
// A local contact in range beats two mutually distant route destinations.
// Reject a rapid reversal while the current target is still viable. Losing
// the weapon, the target or its visibility must always release this guard.
static int protectLock(void *u,void *h,State *s,void *old,void *next,int f,int reacquire=0) {
    int oldID=I(old,0x10), nextID=I(next,0x10);
    int reversal=s->nativeBefore==nextID && f<s->nativeUntil;
    int settling=f<s->settleUntil;
    int protectedNow=settling || (s->guardTarget==oldID && f<s->guardNext) ||
                     (s->verified==oldID && f<s->verifiedUntil) ||
                     ((oldID==s->tactical || oldID==s->aid) && f<s->issuedAt+64);
    if (!protectedNow && !reversal) return 0;
    Shot a,b;
    if (!hostile(h,old) || !shot(u,old,&a) || (a.shooter==u && !allowed(u,old,h))) return 0;
    int error=fireError(u,old,&a);
    if (!legalFire(error)) {
        // A temporarily empty magazine affects every target of this gun.
        // Never force an attack on a blocked gun. Reject the switch only
        // when the proposed replacement is blocked in the same way.
        if ((error==1 || error==6) && shot(u,next,&b) && b.shooter==a.shooter && b.slot==a.slot) {
            if (fireError(u,next,&b)==error ||
                (reacquire && f-s->guardLast<=16 && nativeRange(u,old,a) &&
                 !nativeRange(u,next,b))) {
                order_stats[25]++;return 2;
            }
        }
        return 0;
    }
    int inRange=nativeRange(u,old,a);
    if (reacquire && !inRange && !settling &&
        distance2(I(u,0x9c),I(u,0xa0),old)>radius2(a.range+768)) return 0;
    int airborne=air(next) && !air(old);
    int attacking=canattack(u,next,h,&b);
    int reachable=attacking && nativeRange(u,next,b);
    if (airborne && reachable && !reversal && !settling) return 0;
    // A target crossing the range boundary by a fraction of a cell
    // should not send the turret back to its previous bearing every tick.
    if (reversal && !inRange && f-s->guardSince<32 &&
        distance2(I(u,0x9c),I(u,0xa0),old)<=radius2(a.range+256)) {
        order_stats[12]++;return 1;
    }
    if (!inRange && reachable && (!settling ||
        distance2(I(u,0x9c),I(u,0xa0),old)>radius2(a.range+768))) return 0;
    if (!inRange && !settling && !reversal && attacking &&
        distance2(I(u,0x9c),I(u,0xa0),next)<=radius2(b.range+768) &&
        distance2(I(u,0x9c),I(u,0xa0),old)>radius2(a.range+1280)) return 0;
    if (inRange || reversal || settling || !attacking ||
        (protectedNow && (f-s->guardSince<32 ||
            distance2(I(u,0x9c),I(u,0xa0),old)<=radius2(a.range+768)))) {
        order_stats[reversal?12:11]++;
        return 1;
    }
    return 0;
}
static void yieldNative(State *s,int f) {
    s->previousTarget=s->tactical;
    s->avoidUntil=f+180;
    s->tactical=s->pursuit=s->kiteuntil=0;
    s->moveGoal=s->waypoint=0;
    s->tactnext=f+96;
    order_stats[13]++;
}
static int priority(int distance,int range,int efficiency,int power,
                    int flying,int dangerous,int inRange,int supporting) {
    // Distances are measured in 1/16-cell units squared. An AA weapon must
    // be useful against this armor. Favor imminent threats over a cheap lure.
    int score=400-clamp(distance/512,0,390);
    if (inRange) score+=260;
    if (dangerous) score+=150;
    if (flying && dangerous && distance<=radius2(range+384)) score+=500;
    if (supporting) score+=inRange?260:160;
    return score+clamp(efficiency,0,140)*2+clamp(power/4,0,120);
}
static void restoreNative(void *u,void *h,State *s,int f,int delay) {
    void *goal=byid(s->pursuit);
    if (s->tactical>0) {
        s->previousTarget=s->tactical;
        s->avoidUntil=f+160;
    }
    Shot gun;
    if (s->moveGoal) {
        target(u,0); mission(u,2); destination(u,s->moveGoal);
    } else if (goal && hostile(h,goal) && shot(u,goal,&gun)) {
        if (P(u,0x2b4)!=goal || I(u,0xac)!=1) { mission(u,1); target(u,goal); }
        if (!nativeRange(u,goal,gun) && P(u,0x5a4)!=goal) destination(u,goal);
        target_stats[5]++;
    } else {
        destination(u,0); target(u,0);
        mission(u,defending(u)?5:15); target_stats[6]++;
    }
    s->tactical=s->pursuit=s->kiteuntil=0;
    s->moveGoal=s->waypoint=0;
    s->tactnext=f+delay;
}
static void detour(void *u,State *s,void *c,int f,int memory) {
    s->waypoint=c; s->tactical=memory?-2:-1;
    s->tactuntil=f+(memory?180:300); s->flankStart=f;
    s->flankStartX=s->routeX=I(u,0x9c); s->flankStartY=s->routeY=I(u,0xa0);
    s->tactnext=f+60; s->flankCount=0;
    s->routeAdvanced=0;order_stats[30]++;
    target(u,0);mission(u,2);destination(u,c);s->issuedAt=f;
}
static void engage(void *u,State *s,void *v,int f,int inRange) {
    int id=I(v,0x10);
    if (s->tactical!=id) {
        void *before=P(u,0x2b4);
        s->previousTarget=s->tactical>0?s->tactical:(live(before)?I(before,0x10):0);
        s->avoidUntil=f+96; s->changedAt=f;
        s->approachX=I(u,0x9c);s->approachY=I(u,0xa0);s->pursuitStart=f;
    }
    if (s->tactical!=id) s->challenged=0;
    s->tactical=id; s->tactuntil=f+64; s->tactnext=f+16;
    if (P(u,0x2b4)!=v) {
        if (I(u,0xac)!=1) mission(u,1);
        target(u,v);
        if (inRange) haltfire(u,v,s,f);
        else if (P(u,0x5a4)!=v) destination(u,v);
        combat_stats[air(v)?0:1]++; target_stats[1]++;
        s->issuedAt=f;
    }
}
static int interrupt(void *u,void *h,State *s,int f) {
    int x=I(u,0x9c),y=I(u,0xa0),score=0;
    void *chosen=0;
    Neighbors region(x,y,6144);
    while (void *v=region.take()) {
        if (!nearby(u,v,h)) continue;
        int d=distance2(x,y,v);
        Shot a,b;
        if (d>radius2(6144) || !shot(v,u,&b) || !canattack(u,v,h,&a) ||
            d>radius2(a.range) || !nativeRange(u,v,a)) continue;
        int flying=air(v);
        if (!flying && (a.range<=b.range+64 || I(v,0x10)==s->avoided)) continue;
        int next=priority(d,a.range,a.efficiency,a.power,flying,1,1,0);
        if (next>score) { score=next; chosen=v; }
    }
    if (!chosen) return 0;
    engage(u,s,chosen,f,1);combat_stats[7]++;
    return 1;
}
static int followDetour(void *u,void *h,State *s,int f) {
    // A team can consume the waypoint and reinstate its attack on the
    // very next frame. Reissuing the detour keeps clearing that target.
    // Respect the new live order, including when the old threat just died.
    if ((I(u,0xac)==1 || !P(u,0x5a4)) && live(P(u,0x2b4))) {
        yieldNative(s,f);
        order_stats[27]++;
        return 0;
    }
    int memory=s->tactical==-2;
    void *v=memory?0:byid(s->avoided);
    if ((!memory && (!v || !hostile(h,v))) || f>=s->tactuntil || !s->waypoint) {
        restoreNative(u,h,s,f,48);order_stats[2]++;return 0;
    }
    if (!((f+s->id)%8) && interrupt(u,h,s,f)) return 0;
    int x=I(u,0x9c),y=I(u,0xa0);
    if (f>=s->tactnext) {
        int step=absn(x-s->routeX)+absn(y-s->routeY);
        int net=absn(x-s->flankStartX)+absn(y-s->flankStartY);
        s->routeX=x;s->routeY=y;s->tactnext=f+60;
        if (step<128 || (f-s->flankStart>=120 && net<384)) {
            Shot b;
            void *goal=s->moveGoal?s->moveGoal:byid(s->pursuit);
            void *next=(!memory && !s->flankCount && goal && shot(v,u,&b))?
                flank(u,h,goal,v,b.range,s->waypoint):0;
            combat_stats[10]++;s->flankCount++;
            if (!next) {
                s->retry=f+480; restoreNative(u,h,s,f,96);
                combat_stats[4]++; order_stats[3]++;return 0;
            }
            s->waypoint=next;s->issuedAt=0;
        }
    }
    int gx,gy;goalXY(s->waypoint,gx,gy);
    int dx=gx-x,dy=gy-y;
    // Net displacement of at least two cells in the waypoint's half-plane.
    // Count once per route. This is progress, not proof of safe arrival.
    if (!s->routeAdvanced) {
        int sx=(x-s->flankStartX)/16,sy=(y-s->flankStartY)/16;
        if (sx*sx+sy*sy>=32*32 && sx*(gx-s->flankStartX)+sy*(gy-s->flankStartY)>0) {
            s->routeAdvanced=1;order_stats[29]++;
        }
    }
    int scale=absn(dx)>absn(dy)?absn(dx):absn(dy);
    if (scale<256) {order_stats[31]++;restoreNative(u,h,s,f,24);return 0;}
    if (f>=s->issuedAt+16 && (I(u,0xac)!=2 || !P(u,0x5a4) || f>=s->issuedAt+48)) {
        void *c=s->waypoint;
        if (scale>1280) {
            for (int k=1024;k>=512;k-=256) {
                void *p=cellat(x+dx*k/scale,y+dy*k/scale,I(u,0xa4));
                if (pass(u,p)) { c=p; break; }
            }
        }
        if (P(u,0x5a4)!=c || I(u,0xac)!=2) {
            target(u,0);mission(u,2);destination(u,c);
        } else order_stats[4]++;
        s->issuedAt=f;
    }
    return 1;
}
// Native tasks may also pursue a bait unit. Start the leash only after
// contact. A distant script destination or stationary building is exempt.
static int overextended(void *u,void *h,State *s,void *v,int inRange,Shot &gun,int f) {
    if (kindOf(v)==6 || s->aid || s->returnUntil || s->tactical) return 0;
    int x=I(u,0x9c),y=I(u,0xa0);
    if (inRange) {
        s->contact=I(v,0x10); s->contactFrame=f;
        s->contactX=x;s->contactY=y;
        return 0;
    }
    if (!s->contact || I(v,0x10)!=s->contact || f-s->contactFrame>256) return 0;
    int dx=s->contactX-x,dy=s->contactY-y;
    int moved=absn(dx)+absn(dy);
    if (moved<1536 && (f-s->contactFrame<96 || moved<768)) return 0;
    int range=gun.range+384;
    if (distance2(x,y,v)<=radius2(range) && danger(h,x,y,f)<10) return 0;
    s->previousTarget=s->contact;s->avoidUntil=f+144;s->contact=0;
    s->tactnext=f+48;
    // Take one short step back to the last engagement. Never wait in
    // place for the fleeing unit, and let the native team resume.
    void *near=cellat(x+dx*768/moved,y+dy*768/moved,I(u,0xa4));
    target(u,0); destination(u,0);
    if (pass(u,near) && safer(u,h,x+dx*768/moved,y+dy*768/moved)) {
        s->aidHomeX=s->contactX;s->aidHomeY=s->contactY;
        s->returnUntil=f+48;s->chaseReturn=1;
        mission(u,2);destination(u,near);
    } else {
        mission(u,defending(u)?5:15);
    }
    order_stats[14]++;
    return 1;
}
// A ground firing lock must not trap a vehicle under a jumpjet. This
// check also runs on guards without a strategic target or destination.
// Dispatch one free, nearby AA guard. Do not pull a team or a busy
// defender off its task. Multiple callers can share an existing response.
static void requestAA(void *u,void *h,void *enemy,int f) {
    void *best=0;
    int score=2147483647;
    Neighbors area(I(u,0x9c),I(u,0xa0),16*256);
    while(void *v=area.take()){
        if(v==u || !eligible(v,h) || air(v) || attachedVehicle(v) ||
           P(v,0x11c) || P(v,0x2e4) || specialMission(v) ||
           distance2(I(u,0x9c),I(u,0xa0),v)>radius2(16*256))continue;
        Shot aa;
        if(!canattack(v,enemy,h,&aa))continue;
        int d=distance2(I(v,0x9c),I(v,0xa0),enemy);
        if(d>radius2(aa.range+8*256) || d<radius2(aa.minrange))continue;
        if(P(v,0x2b4)==enemy)return;
        if(P(v,0x5d4) || P(v,0x2b4) || P(v,0x5a4) ||
           (I(v,0xac)!=5 && I(v,0xac)!=11))continue;
        State *a=state(v,f,0);
        if(a && (a->aid || a->tactical || a->until || a->jam_until ||
            a->kiteuntil || a->returnUntil || a->resetUntil || f<a->airHelpUntil))continue;
        if(d<score){best=v;score=d;}
    }
    if(!best)return;
    State *a=state(best,f,1);
    if(!a)return;
    a->airHelpUntil=f+180;
    mission(best,1);target(best,enemy);
    strategy_stats[41]++;
}
static int evadeAir(void *u,void *h,State *s,int f) {
    int m=I(u,0xac), escaping=s->tactical==-3;
    if (m!=1 && m!=2 && m!=5 && m!=11 && m!=15 && m!=29) {
        if (escaping) yieldNative(s,f);
        return 0;
    }
    if (s->until || s->jam_until || s->returnUntil || s->resetUntil ||
        P(u,0x11c) || P(u,0x2e4) || air(u)) return 0;
    if (f<s->airPause || f<s->airCheck) return escaping;
    s->airCheck=f+16;
    int x=I(u,0x9c),y=I(u,0xa0),n=0;
    void *threats[8];int ranges[8];
    Neighbors area(x,y,14*256);
    while (void *v=area.take()) {
        if (v==u || P(v,0x21c)==h) continue;
        int k=kindOf(v);
        if ((k!=1 && k!=2 && k!=15) || !air(v) || !hostile(h,v) || !visible(v,h)) continue;
        Shot their,ours;
        int d=distance2(x,y,v);
        if (d>radius2(14*256) || !shot(v,u,&their) ||
            d>radius2(their.range+64) || d<radius2(their.minrange)) continue;
        // Don't treat a reloading AA gun as unable to fight.
        if (shot(u,v,&ours)) continue;
        threats[n]=v;ranges[n]=their.range;
        if (++n==8) break;
    }
    if (!n) {
        s->airFailures=0;
        if (!escaping) return 0;
        restoreNative(u,h,s,f,32);
        strategy_stats[31]++;
        return 1;
    }
    // Count a completed attempt, never a native order interruption.
    // The threat can change while the vehicle is trapped in the same group.
    if(escaping && f<s->tactuntil)return 1;
    if(escaping){
        if(++s->airFailures>=3){
            s->airFailures=0;s->airPause=f+450;
            if(escaping)restoreNative(u,h,s,f,48);
            requestAA(u,h,threats[0],f);
            strategy_stats[40]++;
            return 1;
        }
    }
    static const int dx[]={1,1,0,-1,-1,-1,0,1},dy[]={0,1,1,1,0,-1,-1,-1};
    int best=-2147483647;
    void *choice=0;
    for(int step=4;step>=2;step-=2) for(int j=0;j<8;j++) {
        int i=(j+s->id)&7;
        int cx=x+dx[i]*step*256,cy=y+dy[i]*step*256;
        int worst=2147483647,gain=0;
        for(int a=0;a<n;a++){
            int d=distance2(cx,cy,threats[a]);
            int margin=d-radius2(ranges[a]+128);
            if(margin<worst)worst=margin;
            gain+=clamp(d-distance2(x,y,threats[a]),-32768,32768);
        }
        if(gain<=0)continue;
        int quality=clamp(worst,-65536,512)+gain/8;
        if (quality<=best)continue;
        void *c=cellat(cx,cy,I(u,0xa4));
        if(!pass(u,c) || !safer(u,h,cx,cy))continue;
        choice=c;best=quality;
    }
    if (!choice) {
        s->airCheck=f+32;
        if(escaping)restoreNative(u,h,s,f,32);
        if(++s->airFailures>=3){
            s->airFailures=0;s->airPause=f+450;
            requestAA(u,h,threats[0],f);
            strategy_stats[40]++;
        }
        return 0;
    }
    if (!s->tactical) {
        void *v=P(u,0x2b4), *d=P(u,0x5a4);
        s->pursuit=live(v)?I(v,0x10):s->aid;
        s->moveGoal=!s->pursuit && d && kindOf(d)==11?d:0;
    }
    s->kiteuntil=0;
    s->avoided=I(threats[0],0x10);
    s->retry=f+96;
    detour(u,s,choice,f,0);
    s->tactical=-3;s->tactuntil=f+48;
    strategy_stats[30]++;
    return 1;
}
static int tactical(void *u,void *h,State *s,int f) {
    int m=I(u,0xac);
    void *old=P(u,0x2b4),*goal=0,*lock=0;
    if (m!=1 && m!=2 && m!=5 && m!=11 && m!=15) {
        // A native special mission supersedes any stale combat order.
        s->tactical=0;s->moveGoal=0;s->pursuit=0;return 0;
    }
    if (s->tactical<0) return followDetour(u,h,s,f);
    if (f<s->tactnext || (f+s->id)%16) return 0;
    s->tactnext=f+16;
    int x=I(u,0x9c),y=I(u,0xa0);
    Shot held;
    int firing=0;
    if (s->tactical>0) {
        lock=byid(s->tactical);
        if (lock && canattack(u,lock,h,&held)) {
            firing=nativeRange(u,lock,held);
            int advanced=absn(x-s->approachX)+absn(y-s->approachY);
            if (!firing && (advanced>1536 || f-s->pursuitStart>=96 ||
                distance2(x,y,lock)>radius2(held.range+1536))) {
                s->previousTarget=s->tactical;s->avoidUntil=f+144;
                restoreNative(u,h,s,f,32);order_stats[5]++;return 0;
            }
            if (firing) {s->approachX=x;s->approachY=y;s->pursuitStart=f;}
            if (old!=lock) {
                // One lost target may be restored once. The engine assigning
                // any different live order always ends our intervention.
                if (old || s->challenged) { yieldNative(s,f); return 0; }
                if (f<s->issuedAt+48) return 0;
                mission(u,1); target(u,lock);
                s->issuedAt=f; s->challenged=1;target_stats[2]++;
                return 0;
            }
            if (f<s->tactuntil && (firing || f-s->pursuitStart<32)) {
                combat_stats[9]++;return 0;
            }
            goal=s->moveGoal?s->moveGoal:byid(s->pursuit);
        } else {
            target_stats[3]++;
            if (old!=lock && live(old)) { yieldNative(s,f); return 0; }
            restoreNative(u,h,s,f,48);return 0;
        }
    } else if (live(old) && hostile(h,old)) {
        goal=old;
        if (canattack(u,old,h,&held)) {
            lock=old;firing=nativeRange(u,old,held);
            if (overextended(u,h,s,old,firing,held,f)) return 1;
        }
    } else if (m==2 && P(u,0x5a4) && kindOf(P(u,0x5a4))==11) {
        goal=P(u,0x5a4);
    }
    if (!goal && !lock && m!=5 && m!=11 && m!=15) return 0;
    if (!goal && !lock) {
        if (f<s->nextGuardScan) return 0;
        s->nextGuardScan=f+64;
    }
    if (lock && f<s->settleUntil) return 0;
    if (firing && lock && f<s->verifiedUntil && air(lock)) return 0;

    Plan *p=plans+I(h,0x30);
    void *chosen=0,*dangerous=0,*guards[32];
    int best=-1,heldScore=-1,count=0,reach=0,closest=radius2(6144);
    int immediate=0,chosenFlying=0,help=0;
    Shot own={};
    target_stats[0]++;
    Neighbors region(x,y,6144);
    while (void *v=region.take()) {
        if (!nearby(u,v,h)) continue;
        int d=distance2(x,y,v);
        if (d>radius2(6144) || !visible(v,h)) continue;
        Shot a,b;
        int flying=air(v);
        if (firing && !flying && v!=lock && f<s->verifiedUntil) continue;
        if (!goal && !lock && !flying && d>radius2(12*256)) continue;
        int armed=shot(v,u,&b);
        int r=armed?b.range:0;
        int close=armed && d<=radius2(r+512);
        int ahead=goal && corridor(u,goal,v,clamp(r+256,768,6144));
        int assisting=p->backup==I(v,0x10) && f<p->backupUntil;
        int defend=p->alarm==I(v,0x10);
        if (!ahead && !close && !flying && !assisting && !defend && v!=lock) continue;
        if (!goal && !lock && !armed) continue;
        if (armed && count<32) guards[count++]=v;
        int usable=canattack(u,v,h,&a);
        if (armed && !usable && (!flying || f>=s->airPause) && goal && (ahead || close) &&
            d<closest && !(s->avoided==I(v,0x10) && f<s->retry)) {
            closest=d; dangerous=v;reach=r;
        }
        if (!usable) continue;
        int now=d<=radius2(a.range+384) && nativeRange(u,v,a);
        // Free guards and detour escorts do not abandon their area.
        if (!now && (!goal || (!ahead && !defend && !assisting && !flying))) continue;
        if (!now && v!=goal && d>radius2(a.range+1024)) continue;
        if (!now && !armed && !assisting && !defend && v!=goal) continue;
        if ((s->previousTarget==I(v,0x10) && f<s->avoidUntil && v!=lock) ||
            (s->avoided==I(v,0x10) && f<s->retry && !now && v!=goal)) continue;
        int q=priority(d,a.range,a.efficiency,a.power,flying,armed,now,assisting||defend);
        if (v==lock) { q+=100; heldScore=q; }
        if (q<=best) continue;
        best=q; chosen=v; own=a; immediate=now;chosenFlying=flying;help=assisting;
    }
    // Hysteresis: small distance changes cannot dislodge a serviceable gun.
    if (lock && firing && (chosen==lock || !chosen || best<heldScore+145 ||
                           (s->tactical>0 && f-s->changedAt<64))) {
        if (s->tactical) {
            s->tactuntil=f+32;

        }
        combat_stats[9]++;return 0;
    }
    // A valid original long-distance order remains authoritative. Only
    // local interceptions can be abandoned for exceeding the pursuit leash.
    if (!s->tactical) {
        s->pursuit=goal && live(goal)?I(goal,0x10):0;
        s->moveGoal=s->pursuit?0:goal;
    }
    if (chosen && !chosenFlying && !wins(u,h,chosen,own,guards,count)) {
        Shot answer;
        if (shot(chosen,u,&answer) && !(immediate && own.range>answer.range+64)) {
            if (distance2(x,y,chosen)<=closest) { dangerous=chosen;reach=answer.range; }
            chosen=0;
        }
    }
    if (dangerous && goal && !(chosen && immediate) &&
        !(s->avoided==I(dangerous,0x10) && f<s->retry)) {
        void *c=flank(u,h,goal,dangerous,reach,0);
        s->avoided=I(dangerous,0x10);s->retry=f+450;
        if (c) {
            detour(u,s,c,f,0);combat_stats[air(dangerous)?2:3]++;return 1;
        }
        combat_stats[4]++;
        if (s->tactical) restoreNative(u,h,s,f,80);
        else {s->pursuit=0;s->moveGoal=0;s->tactnext=f+80;}
        return 0;
    }
    if (!chosen || chosen==goal) {
        if (s->tactical) {restoreNative(u,h,s,f,24);return 0;}
        if (!firing && goal && f>=s->watchAt && !s->aid &&
            !defending(u) && !dangerous) {
            s->watchAt=f+96;
            void *c=learnedTurn(u,h,goal,f);
            if (c) {
                s->watchAt=f+600;detour(u,s,c,f,1);strategy_stats[15]++;
                return 1;
            }
        }
        if (live(old) && !lock) {
            Shot test;
            if (!shot(u,old,&test) && m==1) {
                target(u,0);destination(u,0);mission(u,defending(u)?5:15);
                order_stats[6]++;s->tactnext=f+48;
            }
        }
        s->pursuit=0;s->moveGoal=0;target_stats[4]++;return 0;
    }
    if (chosen!=lock && s->tactical && f<s->changedAt+64 && !immediate) return 0;
    if (lock && chosen!=lock && protectLock(u,h,s,lock,chosen,f)) return 0;
    if (help && chosen!=old) {
        strategy_stats[17]++;
        if (immediate && jointFire(h,chosen)) strategy_stats[29]++;
    }
    if (chosenFlying && old && old!=chosen) order_stats[7]++;
    engage(u,s,chosen,f,immediate);
    return 0;
}

/* Quantile spread ignores a few stuck stragglers. Only marching teams qualify.
 * Front elements leave the attack script temporarily; rear elements catch up. */
static int regroup(void*u,void*h,State*s,int f){
 void*t=P(u,0x5d4),*v,*goal,*best=0;int i,j,n=0,xs[128],ys[128],ps[128],dx,dy,scale,median,spread,ownp,bx=0,by=0,bscore=-1;
 if(!t||f<s->cooldown||(f+I(u,0x10))%32)return 0;
 if(!P(t,0x24))return 0;
 if(I(u,0xac)!=1&&I(u,0xac)!=2&&I(u,0xac)!=15)return 0;
 if(f-s->hit<90){regroup_stats[5]++;return 0;}
 goal=P(u,0x2b4);if(!live(goal))return 0;
 for(v=P(t,0x54),i=0;v&&i<128;v=P(v,0x5d8),i++){if(eligible(v,h)){xs[n]=I(v,0x9c);ys[n]=I(v,0xa0);n++;}}
 if(n<10)return 0;
 {int cx=0,cy=0;for(i=0;i<n;i++){cx+=xs[i];cy+=ys[i];}cx/=n;cy/=n;dx=I(goal,0x9c)-cx;dy=I(goal,0xa0)-cy;}
 scale=absn(dx)>absn(dy)?absn(dx):absn(dy);if(!scale)return 0;dx=dx*256/scale;dy=dy*256/scale;
 for(i=0;i<n;i++)ps[i]=(xs[i]*dx+ys[i]*dy)/256;
 for(i=1;i<n;i++){int a=ps[i];j=i;while(j&&ps[j-1]>a){ps[j]=ps[j-1];j--;}ps[j]=a;}
 median=ps[n/2];spread=ps[n*9/10]-ps[n/10];ownp=(I(u,0x9c)*dx+I(u,0xa0)*dy)/256;regroup_stats[0]++;
 if(spread<3072||ownp<median+1024)return 0;regroup_stats[1]++;
 {int held=0;for(i=0;i<STATE_COUNT;i++)if(states[i].oldteam==t&&states[i].rally&&states[i].until>f)held++;if(held>=n/3)return 0;}
 /* Do not halt tanks already close to their combat target. */
 if(dist(u,goal)<3072){regroup_stats[5]++;return 0;}
 for(i=-2;i<=2;i++)for(j=-2;j<=2;j++){int x=I(u,0x9c)+i*512,y=I(u,0xa0)+j*512,open=0,a,b;void*c;
  if((x-I(u,0x9c))*dx+(y-I(u,0xa0))*dy>512*256)continue;
  c=cellat(x,y,I(u,0xa4));if(!pass(u,c))continue;
  for(a=-2;a<=2;a++)for(b=-2;b<=2;b++)open+=pass(u,cellat(x+a*256,y+b*256,I(u,0xa4)));
  if(open>=20&&open>bscore){bscore=open;best=c;bx=x;by=y;}
 }
 if(!best){regroup_stats[2]++;return 0;}
 s->oldteam=t;s->teamid=I(t,0x10);s->rally=1;s->until=f+150;s->cell=best;s->rx=bx;s->ry=by;s->issuedAt=f;
 ((void(__thiscall*)(void*,void*,int,int))0x6ea870)(t,u,-1,0);
 target(u,0);mission(u,2);destination(u,best);regroup_stats[3]++;return 1;
}
/* If an AI ground unit has had an active move/attack order for 900 frames,
 * repeatedly changing orders, and either barely moved or looped around its
 * starting point, send it to a deterministic nearby cell for a short period.
 * The deterministic offset keeps peer simulations in sync. */
static int unjam(void*u,void*h,State*s,int f){
 int m=I(u,0xac),x=I(u,0x9c),y=I(u,0xa0),dx,dy,moved,k,ox,oy;U seed;void*t=P(u,0x2b4),*d=P(u,0x5a4),*c;
 void*jam_cell;
 if(!jam_enabled)return 0;
 if(s->jam_until){
  jam_stats[4]++;
  if(f>=s->jam_until||!BYTE(u,0x90)||!P(u,0x21c)){
   void *restore=byid(s->jamTargetId);
   if(restore&&!hostile(h,restore))restore=0;
   void *dest=s->jamDestinationCell?s->jam_last_destination:byid(s->jamDestinationId);
   target(u,restore);mission(u,restore||dest?s->jam_mission:15);destination(u,dest);
   s->jam_until=0;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_last_target=t;s->jam_last_destination=d;
   s->jam_sample=f;s->jam_x=x;s->jam_y=y;s->jam_anchor_x=x;s->jam_anchor_y=y;jam_stats[2]++;return 0;
  }
  return 1;
 }
 if((m!=1&&m!=2)||(!t&&!d)){s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_sample=f;s->jam_x=x;s->jam_y=y;s->jam_anchor_x=x;s->jam_anchor_y=y;s->jam_mission=m;s->jam_last_target=t;s->jam_last_destination=d;return 0;}
 if(f-s->jam_sample<16)return 0;
 moved=absn(x-s->jam_x)+absn(y-s->jam_y);s->jam_path+=moved;
 if(s->jam_elapsed<900)s->jam_elapsed+=16;
 if(m!=s->jam_mission||t!=s->jam_last_target||d!=s->jam_last_destination){if(s->jam_orders<3)s->jam_orders++;jam_stats[5]++;}
 s->jam_mission=m;s->jam_last_target=t;s->jam_last_destination=d;s->jam_sample=f;s->jam_x=x;s->jam_y=y;
 jam_stats[0]++;
 dx=absn(x-s->jam_anchor_x);dy=absn(y-s->jam_anchor_y);
 if(s->jam_elapsed<900||s->jam_orders<3||!(dx+dy<1024||(s->jam_path>4096&&dx+dy<2048)))return 0;
 jam_cell=0;
 seed=(U)I(u,0x10)*1664525u+(U)f*1013904223u+(U)I(h,0x30)*747796405u;
 for(k=0;k<16;k++){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;ox=(int)(seed%11)-5;seed=seed*1664525u+1013904223u;oy=(int)(seed%11)-5;if(absn(ox)+absn(oy)<5)continue;
  c=cellat(x+ox*256,y+oy*256,I(u,0xa4));if(!c||!pass(u,c))continue;jam_cell=c;break;}
 if(!jam_cell){jam_stats[3]++;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_anchor_x=x;s->jam_anchor_y=y;return 0;}
 Shot gun;
 if(live(t)&&canattack(u,t,h,&gun)&&nativeRange(u,t,gun)){s->jam_elapsed=0;return 0;}
 s->jamTargetId=live(t)?I(t,0x10):0;s->jamDestinationId=live(d)?I(d,0x10):0;
 s->jamDestinationCell=d&&kindOf(d)==11;
 target(u,0);mission(u,2);destination(u,jam_cell);s->jam_until=f+120;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_anchor_x=x;s->jam_anchor_y=y;jam_stats[1]++;return 1;
}
// Detect failed attack/move orders even when their target never changes.
// A firing unit, an idle sentry and a scripted wait are not traffic jams.
static int progress(void *u,void *h,State *s,int f) {
    if (s->resetUntil) {
        if (f<s->resetUntil && I(u,0xac)==2 && !P(u,0x2b4) &&
            P(u,0x5a4) && f-s->hit>12) return 1;
        s->resetUntil=0;
        if (!P(u,0x2b4) && (I(u,0xac)==2 || I(u,0xac)==5 || I(u,0xac)==15))
            restoreNative(u,h,s,f,64);
        else { s->moveGoal=0; s->pursuit=0; }
        s->probeAt=f+180;
        return 0;
    }
    int m=I(u,0xac);
    if (f<s->probeAt || s->aid || s->returnUntil || s->kiteuntil || s->tactical<0 || s->until) return 0;
    void *v=P(u,0x2b4),*d=P(u,0x5a4);
    int x=I(u,0x9c),y=I(u,0xa0);
    int id=live(v)?I(v,0x10):0;
    int delta=absn(x-s->probeX)+absn(y-s->probeY);
    Shot gun;
    int working=id && canattack(u,v,h,&gun) && nativeRange(u,v,gun);
    // A lost move destination may leave exactly the same mission forever.
    int orphan=(m==2 && !v && !d && I(u,0xb4)==-1);
    int active=orphan || ((m==1 || m==2) && (id || (d && kindOf(d)==11)));
    int blocked=active && s->probeAt && delta<192 && !working &&
                !(id && id==s->probeEnemy && I(v,0x6c)<s->probeHp);
    s->probeX=x;s->probeY=y;s->probeAt=f+64;
    s->probeEnemy=id;s->probeHp=id?I(v,0x6c):0;
    if (!blocked) { s->stuck=0;return 0; }
    if (++s->stuck<2) return 0;
    s->stuck=0;s->probeAt=f+240;
    if (s->tactical>0) {
        s->previousTarget=s->tactical;s->avoidUntil=f+180;
        restoreNative(u,h,s,f,96);order_stats[8]++;return 1;
    }
    if (orphan) {
        mission(u,defending(u)?5:15);
        order_stats[15]++;return 1;
    }
    int gx=x,gy=y;
    if (id) {gx=I(v,0x9c);gy=I(v,0xa0);}
    else goalXY(d,gx,gy);
    if (absn(gx-x)+absn(gy-y)<384) return 0;
    static const int ox[8]={1,1,0,-1,-1,-1,0,1};
    static const int oy[8]={0,1,1,1,0,-1,-1,-1};
    for (int i=0;i<8;i++) {
        int k=(s->id+i)&7,cx=x+ox[k]*512,cy=y+oy[k]*512;
        void *c=cellat(cx,cy,I(u,0xa4));
        if (!pass(u,c) || !safer(u,h,cx,cy)) continue;
        s->pursuit=id;s->moveGoal=id?0:d;s->resetUntil=f+48;
        target(u,0);mission(u,2);destination(u,c);order_stats[9]++;return 1;
    }
    // No legal tile. Let the native mission scheduler reconsider the goal.
    if (id) { mission(u,1);target(u,v);destination(u,v); }
    else {mission(u,2);destination(u,d);}
    order_stats[10]++;return 1;
}
// The ordinary target scan has a 128-cell radius. Here the target
// is already known and visible. Retain weapon, armor and fire checks.
static int defenseShot(void *u,void *v,void *h,Shot *g){
 return hostile(h,v) && visible(v,h) && shot(u,v,g) && legalFire(fireError(u,v,g));
}
#include "ai_strategy_relief.h"
// Issue a defensive attack directly to each capable unit. Team membership
// stays intact so its native script can resume when the alert expires.
static int recall(void *u,void *h,Plan *p,State *s,int f){
 int m=I(u,0xac);
 if(s->homeTarget && (!crisis(p,f) || !p->alarm)){
    void *old=byid(s->priorGoal);
    int was=s->homeTarget,prior=s->fortMission;s->fortMission=0;
    s->priorGoal=s->homeTarget=s->homeUntil=0;
    void *current=P(u,0x2b4);
    if((m==1 || m==5 || m==15 || (m==2 && prior)) && (!live(current) || I(current,0x10)==was)){
       Shot g;
       if(old && defenseShot(u,old,h,&g)){
           mission(u,1);target(u,old);destination(u,old);return 1;
       }
       if(prior){
           target(u,0);destination(u,0);mission(u,prior==11?11:P(u,0x5d4)?15:5);
           s->fortMission=0;return 1;
       }
       if(P(u,0x5d4)){target(u,0);destination(u,0);mission(u,15);return 1;}
    }
 }
 if(!crisis(p,f) || s->until || P(u,0x11c) || P(u,0x2e4) ||
    (m!=1 && m!=2 && m!=5 && m!=11 && m!=15 && m!=21 && m!=29))return 0;
 void *goal=0;
 Shot gun;
 for(int j=-1;j<3;j++){
    int id=j<0?p->alarm:p->threats[j];
    if(!id || (j>=0 && id==p->alarm))continue;
    void *v=byid(id);
    if(v && distance2(p->lossX,p->lossY,v)<=radius2(24*256) &&
       defenseShot(u,v,h,&gun)){goal=v;break;}
 }
 if(!goal)return 0;
 if(s->kiteuntil && s->kiteid==I(goal,0x10) && !s->airLockOnly){
    kite(u,h,s,f);return 1;
 }
 s->aid=s->returnUntil=s->waveEnemy=s->jam_until=s->resetUntil=s->airHelpUntil=0;
 if(s->tactical)yieldNative(s,f);
 if(!s->homeTarget && live(P(u,0x2b4)) && P(u,0x2b4)!=goal &&
    distance2(p->lossX,p->lossY,P(u,0x2b4))>radius2(24*256))
    s->priorGoal=I(P(u,0x2b4),0x10);
 s->homeTarget=I(goal,0x10);s->homeUntil=f+6;
 if(gun.shooter!=u){
    if(!s->fortMission)s->fortMission=m;
    if(enterRange(u,goal,s,gun,f) || kite(u,h,s,f,goal))return 1;
 }
 if(P(u,0x2b4)!=goal || (m!=1 && m!=21)){
    s->kiteuntil=0;
    mission(u,1);target(u,goal);
    if(!nativeRange(u,goal,gun))
       destination(u,goal);
    else if(P(u,0x5a4))destination(u,0);
    strategy_stats[12]++;
 }else if(!s->airLockOnly)kite(u,h,s,f);
 return 1;
}
extern "C" void __cdecl tick(void*u){
 int f=*(int*)0xa8ed84,i,healthy=0,near=0,retiring=0,maxhp,dx,dy,scale,xyz[3],cx,cy,k;void*h,*enemy,*cover=0,*cell=0;State*s;
 if(!gameModeAI())return;
 h=P(u,0x21c);if(!computer(h)||(P(u,0)!=(void*)0x7f5c70&&P(u,0)!=(void*)0x7eb058)||!BYTE(u,0x90)||BYTE(u,0x81)||I(u,0x6c)<=0)return;
 syncFrame(f);
 if(attachedVehicle(u))return;
 if(P(u,0)==(void*)0x7f5c70 && !I(u,0x114) && !((f+I(u,0x10))%4) && openCarrier(u) && !BYTE(unit_type(u),0xcce)){
    Plan *p=planFor(h);
    if(crisis(p,f)>=2 && !specialMission(u)){
        makeIndex(f);s=state(u,f);
        if(indexed && s){review(p,h,f);if(fillCarrier(u,h,p,s,f))return;}
    }
 }
 if(!eligible(u,h)){
  // Naval transports share weapon evaluation but never get land routes.
  if(P(u,0)==(void*)0x7f5c70 && I(u,0x114)>0 && openCarrier(u) &&
     BYTE(unit_type(u),0xcce) && !specialMission(u) && mobilizable(u)){
    if((f+I(u,0x10))%4)return;
    s=state(u,f);if(!s)return;
    void *goal=P(u,0x2b4);
    if(!goal)goal=passengerContact(u,h);
    if(goal || s->kiteuntil){
        makeIndex(f);
        if(indexed)kite(u,h,s,f,goal);
    }
    return;
  }
  // An AirPower Jumpjet (e.g. a Kirov) is a UnitClass, but not a
  // ground combatant. Allow emergency defense without ground maneuvers.
  int m=I(u,0xac);
  if(P(u,0)!=(void*)0x7f5c70)return;
  Plan *p=planFor(h);
  s=state(u,f,0);
  int emergency=crisis(p,f) || (s && s->homeTarget);
  if(!emergency && ((m!=1 && m!=15) || !P(u,0x2b4)))return;
  void *type=unit_type(u);
  if(!type || I(type,0x3bc)!=9 || BYTE(type,0xcce) || !air(u) || specialMission(u))return;
  s=state(u,f);
  if(s){
    s->airLockOnly=1;
    if(emergency && !((f+s->id)%4)){
       makeIndex(f);
       if(indexed){review(p,h,f);if(recall(u,h,p,s,f))return;}
    }
    if(P(u,0x2b4))observeLock(s,u,P(u,0x2b4),f);
  }
  return;
 }
 if(specialMission(u)){combat_stats[11]++;return;}
 stats[6]=f;stats[7]=0x57415743;s=state(u,f);if(!s)return;
 s->airLockOnly=0;
 if(I(u,0x6c)<s->hp){remember(h,u,s,f);s->hit=f;}s->hp=I(u,0x6c);
 observeLock(s,u,P(u,0x2b4),f);
 if((f+I(u,0x10))%4)return;stats[0]++;
 makeIndex(f);
 if(!indexed)return;
 Plan *p=planFor(h);
 review(p,h,f);
 if((s->loadNext>f && P(u,0)==(void*)0x7eb058 && P(u,0x5a4)) || I(u,0xac)==7)return;
 if(march(u,h,p,s,f))return;
 if(recall(u,h,p,s,f))return;
 if(evadeAir(u,h,s,f))return;
 // Range control precedes march, reinforcement and regroup commands.
 // A halt still permits target evaluation (especially nearby air threats).
 int wounded=I(u,0x6c)*100<=I(unit_type(u),0xa0)*40&&f-s->hit<=45;
 void *contact=P(u,0x2b4);
 if(!contact && !s->until && !s->tactical && !s->aid && !s->returnUntil &&
    !s->jam_until && !s->resetUntil && !s->kiteuntil && mobilizable(u)){
    void *passengerGoal=passengerContact(u,h);
    if(passengerGoal && kite(u,h,s,f,passengerGoal))return;
 }
 int holding=0;
 if(s->kiteuntil || (contact && !s->until && !s->jam_until && !s->resetUntil &&
    !s->returnUntil && s->tactical>=0 && (!wounded||s->tactical>0||s->aid))){
    holding=kite(u,h,s,f);
    if(s->kiteuntil)return;
 }
 if(f<s->airHelpUntil && live(P(u,0x2b4)) && air(P(u,0x2b4)) &&
    hostile(h,P(u,0x2b4)))return;
 if(!s->resetUntil && !s->aid && !s->returnUntil && !s->until &&
    !s->kiteuntil && s->tactical>=0 && unjam(u,h,s,f))return;
 if(s->until>f){
  if(s->rally&&s->until-f<102){int count=0,close=0,tc=*(int*)0x8b40f8;void**td=*(void***)0x8b40ec;
   if(tc>0&&tc<4096)for(i=0;i<tc;i++)if(td[i]==s->oldteam){void*v=P(td[i],0x54);int z;for(z=0;v&&z<128;z++,v=P(v,0x5d8))if(eligible(v,h)){count++;if(absn(I(v,0x9c)-s->rx)+absn(I(v,0xa0)-s->ry)<2048)close++;}break;}
   if(!count||close*100>=count*70)s->until=f;
  }
  if(s->rally&&f-s->hit<30)s->until=f;
  if(s->until>f){
   if(f>=s->issuedAt+32 && (I(u,0xac)!=2 || (P(u,0x5a4) && P(u,0x5a4)!=s->cell))){
    target(u,0);mission(u,2);destination(u,s->cell);s->issuedAt=f;
   }
   if(!P(u,0x5a4)&&s->until-f<=96)s->until=f;
   else return;
  }
 }
 if(s->until){s->until=0;s->cooldown=f+450;destination(u,0);target(u,0);mission(u,5);
  if(s->teamid){int tc=*(int*)0x8b40f8;void**td=*(void***)0x8b40ec;if(tc>0&&tc<4096)for(i=0;i<tc;i++){void*t=td[i];if(t==s->oldteam&&I(t,0x10)==s->teamid&&P(t,0x2c)==h){((int(__thiscall*)(void*,void*,int))0x6ea500)(t,u,1);break;}}s->teamid=0;}
  mission(u,15);if(s->rally){regroup_stats[4]++;s->rally=0;s->cooldown=f+180;}else stats[2]++;return;}
 if(!holding && waveOrder(u,h,p,s,f))return;
 if(progress(u,h,s,f))return;
 if(assist(u,h,p,s,f))return;
 if(!holding&&!s->aid&&!s->kiteuntil&&!s->tactical&&regroup(u,h,s,f))return;
 /* Wounded units may finish an existing engagement or defend a detour. */
 if(!s->aid&&!s->kiteuntil&&(!wounded||s->tactical<0)&&tactical(u,h,s,f))return;
 if(holding)return;
 if(P(u,0x2b4)!=contact && (!wounded||s->tactical>0)&&kite(u,h,s,f))return;
 maxhp=I(unit_type(u),0xa0);
 if(I(u,0x6c)*100>maxhp*40||f-s->hit>45||f<s->cooldown||s->aid)return;
 if(I(u,0xac)!=1&&I(u,0xac)!=15&&I(u,0xac)!=2)return;
 enemy=P(u,0x2b4);if(!enemy||!BYTE(enemy,0x90)||I(enemy,0x6c)<=0)return;
 Neighbors friends(I(u,0x9c),I(u,0xa0),2048);
 while(void*v=friends.take()){if(!eligible(v,h)||dist(u,v)>2048)continue;near++;
  State *vs=state(v,f,0);
  if(vs&&vs->until>f){retiring++;continue;}
  if(v!=u&&I(v,0x6c)*100>=I(unit_type(v),0xa0)*65){healthy++;if(!cover||dist(v,enemy)<dist(cover,enemy))cover=v;}
 }
 stats[4]=retiring;stats[5]=healthy;
 if(healthy<2||retiring>=((near/4)>0?near/4:1)||!cover)return;
 dx=I(cover,0x9c)-I(enemy,0x9c);dy=I(cover,0xa0)-I(enemy,0xa0);scale=absn(dx)>absn(dy)?absn(dx):absn(dy);if(!scale)return;
 cx=I(cover,0x9c)+dx*768/scale;cy=I(cover,0xa0)+dy*768/scale;xyz[2]=I(u,0xa4);
 for(k=0;k<25;k++){int ox=k%5-2,oy=k/5-2;
  xyz[0]=cx+ox*256;xyz[1]=cy+oy*256;
  if((xyz[0]-I(u,0x9c))*dx+(xyz[1]-I(u,0xa0))*dy<=0)continue;
  cell=((void*(__thiscall*)(void*,int*))0x565730)((void*)0x87f7e8,xyz);if(!cell)continue;
  if(((int(__thiscall*)(void*,void*,int,int,void*,int))(*(U*)(*(U*)u+0x1ac)))(u,cell,-1,-1,0,0)==0)break;
 }if(k==25){stats[3]++;return;}
 // The old local intercept has been superseded by withdrawal. It must
 // not reset the team's new order on the first scan after rejoining.
 if(s->tactical)yieldNative(s,f);
 s->until=f+150;s->cell=cell;s->issuedAt=f;stats[1]++;
 if(P(u,0x5d4)){void*t=P(u,0x5d4);s->oldteam=t;s->teamid=I(t,0x10);((void(__thiscall*)(void*,void*,int,int))0x6ea870)(t,u,-1,0);}
 target(u,0);mission(u,2);destination(u,cell);
}
// The team attack loop normally queues Attack, clears both target and
// destination, then reinstates its focus. Waiting until SetTarget would
// lose the flank waypoint before we could recognize this duplicate order.
extern "C" int __cdecl keepRoute(void *u,void *team) {
    if (!gameModeAI() || !u || attachedVehicle(u) || !team ||
        P(u,0x5d4)!=team || !P(team,0x40) || !alive(u)) return 0;
    if (P(u,0)!=(void*)0x7f5c70 && P(u,0)!=(void*)0x7eb058) return 0;
    int f=*(int*)0xa8ed84;
    State *s=state(u,f,0);
    if(s && f>=s->seen && f-s->seen<=4 && computer(P(u,0x21c)) &&
       ((s->marchHouse && f<s->marchEnd) || (s->fortMission && f<s->homeUntil)))return 1;
    if(s && f>=s->seen && f<s->homeUntil && live(P(u,0x2b4)) &&
       I(P(u,0x2b4),0x10)==s->homeTarget && computer(P(u,0x21c)))return 1;
    if (!P(u,0x5a4) || P(u,0x2b4) || !s || s->tactical>=0 || f>=s->tactuntil || f<s->seen ||
        f-s->seen>4 || !s->waypoint || !s->pursuit) return 0;
    if (I(u,0xac)!=2 && I(u,0xb4)!=2) return 0;
    void *h=P(u,0x21c), *goal=P(team,0x40);
    if (!computer(h) || !live(goal) || I(goal,0x10)!=s->pursuit ||
        !hostile(h,goal) || kindOf(P(u,0x5a4))!=11) return 0;
    order_stats[28]++;
    return 1;
}
extern "C" __declspec(naked) void team_route_hook(void) { __asm {
    pushfd
    pushad
    push edi
    push esi
    call keepRoute
    add esp,8
    test eax,eax
    jz native_team_order
    popad
    popfd
    push 06eb807h
    ret
native_team_order:
    popad
    popfd
    mov edx,[esi]
    push 3
    mov ecx,esi
    push 06eb7bdh
    ret
}}

// Unit/Infantry::SetTarget can run several times between tactical scans.
// Keep a recently verified opponent while the weapon is turning/reloading.
// Always honor explicit clears. Return
// 0 for native, 1 for no change or a revalidated object for re-acquisition.
// No wall clock, local player data or pointer sorting.
extern "C" int __cdecl keepTarget(void *u,void *next,int infantry) {
    if (settingTarget || !next || !gameModeAI() ||
        P(u,0)!=(infantry?(void*)0x7eb058:(void*)0x7f5c70)) return 0;
    void *old=P(u,0x2b4);
    if (old==next || !alive(u) || attachedVehicle(u)) return 0;
    int m=I(u,0xac);
    // Rescue (21) periodically clears and scans for hostile targets. Apply
    // only enemy lock protection here, never change the rescue mission.
    if (m!=1 && m!=2 && m!=15 && m!=5 && m!=11 && m!=21 && m!=29) return 0;
    void *h=P(u,0x21c);
    if (!computer(h)) return 0;
    int f=*(int*)0xa8ed84;
    State *s=state(u,f,0);
    if (!s || s->seen>f || f-s->seen>4) return 0;
    if(s->marchHouse && !s->marchArrived && f<s->marchEnd && live(next) && hostile(h,next))return 1;
    if(f<s->homeUntil && live(old) && I(old,0x10)==s->homeTarget &&
       live(next) && hostile(h,next))return 1;
    if (s->tactical==-3 && f<s->tactuntil && live(next) && hostile(h,next))return 1;
    if (s->airLockOnly && ((m!=1 && m!=15) || !air(u))) return 0;
    // Retaliation bypasses the ordinary passive-house autofire filter.
    // Keep an active team's viable enemy instead of bouncing between it
    // and a civilian firing at this unit. Explicit clears, friendly orders
    // and units without an actionable team target remain native.
    if ((m==1 || m==2 || m==15) && P(u,0x5d4) && live(next) && P(next,0x2b4)==u) {
        void *other=P(next,0x21c);
        if (other && P(other,0x34) && BYTE(P(other,0x34),0x1a6) &&
            other!=h && !inAlliance(h,other)) {
            void *held=old;
            if (!held && f-s->guardLast<=32 && indexed && f-indexFrame<=4)
                held=byid(s->guardTarget);
            Shot gun;
            if (live(held) && canattack(u,held,h,&gun)) {
                order_stats[26]++;
                return 1;
            }
        }
    }
    // Opportunity fire and retaliation can select different targets only
    // four frames apart while a withdrawal is under way. Commit to the
    // ordered move until it expires, is interrupted or loses its waypoint.
    // An in-range tactical interrupt uses target() and remains possible.
    int moving=f<s->until || f<s->jam_until || f<s->resetUntil ||
               f<s->returnUntil || (s->tactical<0 && f<s->tactuntil) ||
               f<s->kiteuntil;
    if (moving && !old && ((m==2 && P(u,0x5a4)) ||
        (f<s->until && f-s->issuedAt<32 && m!=21 && m!=29)) &&
        live(next) && hostile(h,next)) {
        order_stats[20]++;
        return 1;
    }
    if (!old) {
        // Some native requests explicitly clear a target immediately
        // before setting the next one. Always honor the clear. Redirect
        // only a subsequent combat acquisition inside the current firing
        // interval, and only after revalidating the former opponent.
        if (!s->guardTarget || !live(next) || !hostile(h,next) ||
            s->guardTarget==I(next,0x10) || f-s->guardLast>32 ||
            (f>=s->guardNext && f>=s->settleUntil && f>=s->nativeUntil) ||
            (!s->airLockOnly && (!indexed || f-indexFrame>4))) return 0;
        // AirPower never enters the ground scan. A lone airship may
        // therefore be the first user of the index after a native clear.
        if (s->airLockOnly) makeIndex(f);
        void *held=byid(s->guardTarget);
        if (!held || !hostile(h,held)) return 0;
        int hold=protectLock(u,h,s,held,next,f,1);
        if (!hold) return 0;
        if (hold==2) return 1;
        order_stats[19]++;
        return (int)held;
    }
    if (!live(next) || !live(old) || !hostile(h,next) || !hostile(h,old)) return 0;
    if (protectLock(u,h,s,old,next,f)) return 1;
    s->nativeBefore=I(old,0x10);
    s->nativeUntil=f+144;
    return 0;
}
extern "C" __declspec(naked) void unit_target_hook(void) { __asm {
    pushfd
    pushad
    push 0
    push dword ptr [esp+02ch]
    push ecx
    call keepTarget
    add esp,12
    cmp eax,1
    je ignore_unit_target
    test eax,eax
    jz original_unit_target
    mov [esp+028h],eax
    jmp original_unit_target
ignore_unit_target:
    popad
    popfd
    ret 4
original_unit_target:
    popad
    popfd
    sub esp,0ch
    push ebx
    push esi
    push 06fcdb5h
    ret
}}
extern "C" __declspec(naked) void infantry_target_hook(void) { __asm {
    pushfd
    pushad
    push 1
    push dword ptr [esp+02ch]
    push ecx
    call keepTarget
    add esp,12
    cmp eax,1
    je ignore_infantry_target
    test eax,eax
    jz original_infantry_target
    mov [esp+028h],eax
    jmp original_infantry_target
ignore_infantry_target:
    popad
    popfd
    ret 4
original_infantry_target:
    popad
    popfd
    push ebx
    push esi
    mov esi,ecx
    push edi
    push 051b1f5h
    ret
}}

extern "C" __declspec(naked) void hook(void){__asm{
 pushfd
 pushad
 push ecx
 call tick
 add esp,4
 popad
 popfd
 sub esp,20h
 push ebx
 push ebp
 push esi
 push edi
 push 07360c7h
 ret
}}

extern "C" __declspec(naked) void infantry_hook(void){__asm{
 pushfd
 pushad
 push ecx
 call tick
 add esp,4
 popad
 popfd
 sub esp,0ch
 push ebp
 push esi
 mov esi,ecx
 push 051bab7h
 ret
}}
