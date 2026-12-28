/* Deterministic skirmish AI ground-combat controller.
 * Native unit update, movement, damage and production remain authoritative. */
typedef unsigned int U;
typedef unsigned char B;
#define I(p,o) (*(int*)((B*)(p)+(o)))
#define P(p,o) (*(void**)((B*)(p)+(o)))
#define BYTE(p,o) (*((B*)(p)+(o)))
typedef struct {int id, seen, hp, hit, until, cooldown, teamid, rally;
 // A rally and a tactical detour are mutually exclusive.
 union { struct {int rx,ry;}; struct {int routeX,routeY;}; };
 int tactical, tactuntil, tactnext, kiteid, kiteuntil, pursuit, avoided, retry;
 int jam_sample,jam_path,jam_x,jam_y,jam_anchor_x,jam_anchor_y;
 unsigned short lastDistance,lastSample;
 int jam_until;
 unsigned short jam_elapsed;
 B jam_orders,jam_mission;
 void *unit,*cell,*oldteam,*waypoint,*moveGoal,*jam_last_target,*jam_last_destination; } State;
static State states[2048];
static int previous_frame;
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
static int eq(char*a,char*b) {while(*a&&*a==*b){a++;b++;}return *a==*b;}
static int absn(int a){return a<0?-a:a;}
static int dist(void*a,void*b){return absn(I(a,0x9c)-I(b,0x9c))+absn(I(a,0xa0)-I(b,0xa0));}
static void* unit_type(void*u){return ((void*(__thiscall*)(void*))(*(U*)(*(U*)u+0x84)))(u);}
static int eligible(void*u,void*h) {
 void*t;int category;
 if(!u||(P(u,0)!=(void*)0x7f5c70&&P(u,0)!=(void*)0x7eb058)||!BYTE(u,0x90)||I(u,0x6c)<=0||P(u,0x21c)!=h)return 0;
 t=unit_type(u);if(!t||I(t,0xa0)<=0||BYTE(t,0xcce))return 0;
 category=I(t,0x3bc);
 if(P(u,0)==(void*)0x7eb058||(category>=3&&category<=6))return 1;
 // Armed support vehicles and transports include FV (Category=Transport).
 if(category==7||category==8){
  for(int i=0;i<2;i++){
   void*w=((void*(__thiscall*)(void*,int))(*(U*)(*(U*)u+0x3f8)))(u,i);
   if(w&&P(w,0)&&I(P(w,0),0xa4)>0)return 1;
  }
 }
 return 0;
}
static State* state(void*u,int f){
 U slot=((U)I(u,0x10))&2047; int k;
 for(k=0;k<2048;k++){State*s=states+((slot+k)&2047);
  if(s->unit==u&&s->id==I(u,0x10)){s->seen=f;return s;}
  if(!s->unit||f-s->seen>900){s->unit=u;s->id=I(u,0x10);s->seen=f;s->hp=I(u,0x6c);s->hit=-1000;s->until=0;s->cooldown=0;s->cell=0;s->teamid=0;s->rally=0;s->oldteam=0;s->tactical=0;s->tactuntil=0;s->tactnext=0;s->avoided=0;s->retry=0;s->kiteid=0;s->kiteuntil=0;s->waypoint=0;s->moveGoal=0;s->pursuit=0;
   s->lastDistance=s->lastSample=0;
   s->jam_sample=f;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_x=I(u,0x9c);s->jam_y=I(u,0xa0);s->jam_anchor_x=s->jam_x;s->jam_anchor_y=s->jam_y;s->jam_mission=(B)I(u,0xac);s->jam_until=0;s->jam_last_target=P(u,0x2b4);s->jam_last_destination=P(u,0x5a4);return s;}
 }return 0;
}
static void mission(void*u,int m){((void(__thiscall*)(void*,int))(*(U*)(*(U*)u+0x1f0)))(u,m);}
static void target(void*u,void*t){((void(__thiscall*)(void*,void*))(*(U*)(*(U*)u+0x3c8)))(u,t);}
static void destination(void*u,void*c){((void(__thiscall*)(void*,void*,int))(*(U*)(*(U*)u+0x480)))(u,c,1);}
static void* cellat(int x,int y,int z){int xyz[3];xyz[0]=x;xyz[1]=y;xyz[2]=z;return ((void*(__thiscall*)(void*,int*))0x565730)((void*)0x87f7e8,xyz);}
static int pass(void*u,void*c){int v;if(!c)return 0;v=((int(__thiscall*)(void*,void*,int,int,void*,int))(*(U*)(*(U*)u+0x1ac)))(u,c,-1,-1,0,0);return v==0||v==2;}
static int live(void*v){int i,n=*(int*)0xa8ec88;if(!v||n<0||n>32768)return 0;for(i=0;i<n;i++)if((*(void***)0xa8ec7c)[i]==v)return BYTE(v,0x90)&&!BYTE(v,0x81)&&I(v,0x6c)>0;return 0;}
static void* byid(int id){int i,n=*(int*)0xa8ec88;if(n<0||n>32768)return 0;for(i=0;i<n;i++){void*v=(*(void***)0xa8ec7c)[i];if(v&&I(v,0x10)==id&&BYTE(v,0x90)&&!BYTE(v,0x81)&&I(v,0x6c)>0)return v;}return 0;}
/* The target category mask must include airborne infantry and aircraft.
 * Keep the engine's visibility, disguise and weapon legality checks. */
#define VT(u,o) (*(U*)(*(U*)(u)+(o)))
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
struct Shot { int slot,range,minrange,power; };
static int clamp(int a,int lo,int hi){return a<lo?lo:(a>hi?hi:a);}
static int shot(void*u,void*v,Shot*out){
 int w=((int(__thiscall*)(void*,void*))VT(u,0x2e4))(u,v);
 if(w<0||w>=18)return 0;
 void*slot=((void*(__thiscall*)(void*,int))VT(u,0x3f8))(u,w);
 void*gun=slot?P(slot,0):0;
 if(!gun||I(gun,0xa4)<=0||!P(gun,0xac)||!P(gun,0xa0))return 0;
 int flying=air(v);
 if(!BYTE(P(gun,0xa0),flying?0x2a4:0x2a5))return 0;
 void*wh=P(gun,0xac);
 int armor=I(unit_type(v),0x9c);
 if(armor<0||armor>255||(armor>10&&!P(wh,0x1fc)))return 0;
 // Native GetTotalDamage includes NP2's extended armor table.
 int hit=((int(__fastcall*)(int,void*,int,int))0x489180)(I(gun,0xa4),wh,armor,0);
 if(hit<=0)return 0;
 out->slot=w;
 out->range=((int(__thiscall*)(void*,int))VT(u,0x168))(u,w);
 if(flying)out->range+=I(unit_type(u),0x68c);
 out->minrange=I(gun,0xb8);
 int salvo=clamp(hit,1,100000)*clamp(I(gun,0x9c),1,64);
 out->power=clamp(salvo*32/clamp(I(gun,0xb0),1,3600),1,1000000);
 return out->range>0&&out->range<=32768;
}
static int canattack(void*u,void*v,void*h,Shot*out){
 if(!allowed(u,v,h)||!shot(u,v,out))return 0;
 int e=((int(__thiscall*)(void*,void*,int,int))VT(u,0x3c0))(u,v,out->slot,1);
 return e>=0&&e!=5&&e!=6&&e!=9;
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
static int safer(void*u,void*h,int x,int y){
 int n=I((void*)0xa8ec78,16);
 if(n<0||n>32768)return 0;
 for(int i=0;i<n;i++){
  void*v=(*(void***)0xa8ec7c)[i];Shot b;
  if(!nearby(u,v,h)||!visible(v,h))continue;
  int after=distance2(x,y,v);
  if(after>=distance2(I(u,0x9c),I(u,0xa0),v)||!shot(v,u,&b))continue;
  if(after<radius2(b.range+128))return 0;
 }
 return 1;
}
static void haltfire(void*u,void*v){
 if(P(u,0x5a4)){
  destination(u,0);
  ((B(__thiscall*)(void*))VT(u,0x500))(u);
 }
 if(I(u,0xac)!=1)mission(u,1);
 if(P(u,0x2b4)!=v)target(u,v);
 kite_stats[1]++;
}
static int kite(void*u,void*h,State*s,int f){
 void*v=s->kiteuntil?byid(s->kiteid):P(u,0x2b4);
 Shot own,enemy;
 int guarding=I(u,0xac)==5;
 if(!s->kiteuntil&&!guarding&&I(u,0xac)!=1&&I(u,0xac)!=15&&I(u,0xac)!=2)return 0;
 if(!live(v)||!canattack(u,v,h,&own)){
  if(s->kiteuntil){s->kiteuntil=0;destination(u,0);mission(u,15);}
  return 0;
 }
 if(own.range<384){s->kiteuntil=0;return 0;}
 int r=shot(v,u,&enemy)?enemy.range:0;
 int x=I(u,0x9c),y=I(u,0xa0),d=distance2(x,y,v);
 int advantage=r>0&&own.range>r+64;
 int safe=advantage?r+clamp((own.range-r)/3,48,160):0;
 // Approximate radial distance in integer leptons. Predict relative closing
 // over the next 12 frames, never projecting past the usable firing band.
 int ax=absn(x-I(v,0x9c)),ay=absn(y-I(v,0xa0));
 int radial=clamp(ax>ay?ax+ay*3/8:ay+ax*3/8,0,65535);
 int dt=(unsigned short)(f-s->lastSample),lead=0;
 if(advantage&&s->kiteid==I(v,0x10)&&dt>0&&dt<=12&&s->lastDistance>radial)
  lead=clamp((s->lastDistance-radial)*12/dt,0,clamp(own.range-safe-128,0,640));
 s->kiteid=I(v,0x10);s->lastSample=(unsigned short)f;s->lastDistance=(unsigned short)radial;
 if(s->kiteuntil){
  int release=clamp(safe+lead+96,0,own.range-32);
  if(release<own.minrange+64)release=own.minrange+64;
  if(f<s->kiteuntil&&d<radius2(release)&&P(u,0x5a4))return 1;
  s->kiteuntil=0;mission(u,1);target(u,v);destination(u,0);kite_stats[3]++;
 }
 kite_stats[0]++;
 int inRange=((B(__thiscall*)(void*,void*,int))VT(u,0x3a8))(u,v,own.slot);
 if(advantage)combat_stats[5]++;else combat_stats[6]++;
 // No running away from an enemy with equal or longer reach. Only make
 // room for a genuine minimum range or to restore a usable standoff band.
 if((advantage&&d<radius2(safe+lead))||(own.minrange>0&&d<radius2(own.minrange))){
  int dx=x-I(v,0x9c),dy=y-I(v,0xa0);
  int scale=clamp(absn(dx)>absn(dy)?absn(dx):absn(dy),1,32768);
  if(!dx&&!dy){dx=1;scale=1;}
  for(int i=0;i<9;i++){
   int side=(i%3==0?0:(i%3==1?256:-256)),step=lead>=256?768-(i/3)*256:256+(i/3)*256;
   int cx=x+(dx*step-dy*side)/scale,cy=y+(dy*step+dx*side)/scale;
   int next=distance2(cx,cy,v);
   if(next<=d||next>radius2(own.range-16))continue;
   void*c=cellat(cx,cy,I(u,0xa4));
   if(!pass(u,c)||!safer(u,h,cx,cy))continue;
   if(lead&&d>=radius2(safe))combat_stats[8]++;
   s->kiteuntil=f+36;target(u,0);mission(u,2);destination(u,c);
   kite_stats[2]++;return 1;
  }
  kite_stats[4]++;
 }
 if(!guarding&&inRange){haltfire(u,v);return 1;}
 return 0;
}
// Is v in the forward corridor, or close enough to fire across it?
static int corridor(void*u,void*goal,void*v,int width){
 int dx=(I(goal,0x9c)-I(u,0x9c))/32,dy=(I(goal,0xa0)-I(u,0xa0))/32;
 int vx=(I(v,0x9c)-I(u,0x9c))/32,vy=(I(v,0xa0)-I(u,0xa0))/32;
 int len=dx*dx+dy*dy,dot=vx*dx+vy*dy;
 if(!len||dot<0||dot>len)return 0;
 vx-=dx*dot/len;vy-=dy*dot/len;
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
 int x=I(u,0x9c),y=I(u,0xa0),dx=I(goal,0x9c)-x,dy=I(goal,0xa0)-y;
 int scale=absn(dx)>absn(dy)?absn(dx):absn(dy);
 if(!scale)return 0;
 int vx=I(v,0x9c)-x,vy=I(v,0xa0)-y;
 int sign=(vx*dy-vy*dx>=0)?1:-1;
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
  if(clear>=4)return c;
 }
 return 0;
}
static void resumeOrder(void*u,void*h,State*s,int f){
 void*goal=byid(s->pursuit);
 if(s->moveGoal){target(u,0);mission(u,2);destination(u,s->moveGoal);}
 else if(goal&&hostile(h,goal)){mission(u,1);target(u,goal);destination(u,goal);target_stats[5]++;}
 else{destination(u,0);target(u,0);mission(u,15);target_stats[6]++;}
 s->tactical=0;s->pursuit=0;s->moveGoal=0;s->tactnext=f+32;
}
// Detours may cross a second weapon arc. Prefer a nearby enemy we can
// actually engage from here; don't abandon a flank to chase a distant unit.
static void* intercept(void*u,void*h,State*s,int f){
 int n=*(int*)0xa8ec88,x=I(u,0x9c),y=I(u,0xa0),best=radius2(6144);
 void*chosen=0;
 if(n<1||n>32768)return 0;
 for(int i=0;i<n;i++){
  void*v=(*(void***)0xa8ec7c)[i];Shot a,b;
  if(!nearby(u,v,h))continue;
  int d=distance2(x,y,v);
  if(d>=best||!shot(v,u,&b)||!canattack(u,v,h,&a))continue;
  if(d>radius2(a.range)||!((B(__thiscall*)(void*,void*,int))VT(u,0x3a8))(u,v,a.slot))continue;
  if(!air(v)&&(a.range<=b.range+64||I(v,0x10)==s->avoided))continue;
  chosen=v;best=d;
 }
 if(chosen){
  // The original threat must be reconsidered after this fight.
  s->retry=0;
  s->tactical=I(chosen,0x10);s->tactuntil=f+48;
  mission(u,1);target(u,chosen);destination(u,0);
  ((B(__thiscall*)(void*))VT(u,0x500))(u);
  combat_stats[7]++;combat_stats[air(chosen)?0:1]++;target_stats[1]++;
 }
 return chosen;
}
static int tactical(void*u,void*h,State*s,int f){
 void*old=P(u,0x2b4),*goal=old;int m=I(u,0xac);
 if(s->tactical==-1){
  if(!((f+I(u,0x10))%8)&&intercept(u,h,s,f))return 0;
  void*danger=byid(s->avoided);
  if(!danger||!hostile(h,danger)||f>=s->tactuntil){
   resumeOrder(u,h,s,f);s->tactnext=f+8;return 0;
  }
  if(f>=s->tactnext){
   int moved=absn(I(u,0x9c)-s->routeX)+absn(I(u,0xa0)-s->routeY);
   s->routeX=I(u,0x9c);s->routeY=I(u,0xa0);s->tactnext=f+60;
   if(moved<128){
    Shot b;
    void*dest=s->moveGoal?s->moveGoal:byid(s->pursuit);
    void*next=dest&&shot(danger,u,&b)?flank(u,h,dest,danger,b.range,s->waypoint):0;
    combat_stats[10]++;
    if(!next){resumeOrder(u,h,s,f);combat_stats[4]++;return 0;}
    s->waypoint=next;m=0;
   }
  }
  int point[3]={};
  ((int*(__thiscall*)(void*,int*))VT(s->waypoint,0x48))(s->waypoint,point);
  int dx=point[0]-I(u,0x9c),dy=point[1]-I(u,0xa0);
  int scale=absn(dx)>absn(dy)?absn(dx):absn(dy);
  if(scale<256){
   resumeOrder(u,h,s,f);s->tactnext=f+8;return 0;
  }
  // Short legs keep native pathfinding from cutting across the threat.
  if(m!=2||!P(u,0x5a4)||!((f+I(u,0x10))%48)){
   void*c=s->waypoint;
   if(scale>1280){
    for(int step=1024;step>=512;step-=256){
     void*near=cellat(I(u,0x9c)+dx*step/scale,I(u,0xa0)+dy*step/scale,I(u,0xa4));
     if(pass(u,near)){c=near;break;}
    }
   }
   target(u,0);mission(u,2);destination(u,c);
  }
  return 1;
 }
 if(s->tactical){
  void*v=byid(s->tactical);
  if(!v||!hostile(h,v)||dist(u,v)>8192){
   // A kill must not cause a 32-frame charge through the next defender.
   resumeOrder(u,h,s,f);s->tactnext=f;old=P(u,0x2b4);
   goal=old?old:P(u,0x5a4);
   if(!goal)return 0;
  }else{
  Shot held;
  if(f<s->tactuntil&&canattack(u,v,h,&held)&&
     ((f+I(u,0x10))%16||distance2(I(u,0x9c),I(u,0xa0),v)<=radius2(held.range))){
   if(old!=v){mission(u,1);target(u,v);target_stats[2]++;}
   return 0;
  }
  goal=s->moveGoal?s->moveGoal:byid(s->pursuit);
  if(!goal){resumeOrder(u,h,s,f);return 0;}
  }
 }else{
  if((m!=1&&m!=15&&m!=2)||f<s->tactnext||(f+I(u,0x10))%16)return 0;
  if(!live(old)){
   if(m!=2||!(goal=P(u,0x5a4))||((int(__thiscall*)(void*))VT(goal,0x2c))(goal)!=11)return 0;
   old=0;
  }else if(!hostile(h,old))return 0;
 }
 int n=*(int*)0xa8ec88;
 if(n<=0||n>32768)return 0;
 target_stats[0]++;s->tactnext=f+16;
 void*nearest=0,*guards[32];int best=radius2(6144),count=0,can=0,airborne=0,reach=0;
 Shot own={};
 for(int i=0;i<n;i++){
  void*v=(*(void***)0xa8ec7c)[i];Shot a,b;
  if(!nearby(u,v,h))continue;
  int x=I(u,0x9c),y=I(u,0xa0),d=distance2(x,y,v);
  if(d>radius2(6144))continue;
  if(!corridor(u,goal,v,6144))continue;
  int armed=shot(v,u,&b),r=armed?b.range:0;
  if(!corridor(u,goal,v,clamp(r+128,512,6144)))continue;
  int attackable=canattack(u,v,h,&a);
  if(!attackable&&(!armed||!visible(v,h)))continue;
  if(armed&&count<32)guards[count++]=v;
  if(d>=best)continue;
  nearest=v;can=attackable;airborne=air(v);reach=r;best=d;
  if(can)own=a;
 }
 if(s->tactical>0){
  void*locked=byid(s->tactical);Shot held;
  if(locked&&canattack(u,locked,h,&held)){
   int d=distance2(I(u,0x9c),I(u,0xa0),locked);
   // Keep firing across small changes of order. A much closer threat,
   // a lost target or a weapon change can still break the lock.
   if(d<=radius2(held.range)&&(!nearest||nearest==locked||best*4>=d*3)){
    if(old!=locked){mission(u,1);target(u,locked);}
    s->tactuntil=f+16;combat_stats[9]++;return 0;
   }
  }
 }
 if(!nearest){if(s->tactical)resumeOrder(u,h,s,f);target_stats[4]++;return 0;}
 if(!s->tactical){s->pursuit=old?I(old,0x10):0;s->moveGoal=old?0:goal;}
 if(!can||(!airborne&&!wins(u,h,nearest,own,guards,count))){
  if(s->avoided==I(nearest,0x10)&&f<s->retry){
   if(s->tactical)resumeOrder(u,h,s,f);
   s->pursuit=0;s->moveGoal=0;return 0;
  }
  void*c=flank(u,h,goal,nearest,reach,0);
  s->avoided=I(nearest,0x10);s->retry=f+450;
  if(!c){
   if(s->tactical)resumeOrder(u,h,s,f);
   s->moveGoal=0;s->pursuit=0;s->tactnext=f+32;combat_stats[4]++;return 0;
  }
  s->waypoint=c;s->tactical=-1;s->tactuntil=f+420;
  s->routeX=I(u,0x9c);s->routeY=I(u,0xa0);s->tactnext=f+60;
  target(u,0);mission(u,2);destination(u,c);combat_stats[airborne?2:3]++;return 1;
 }
 if(nearest==goal){
  if(s->tactical)resumeOrder(u,h,s,f);
  s->pursuit=0;s->moveGoal=0;return 0;
 }
 s->tactical=I(nearest,0x10);s->tactuntil=f+48;
 if(old!=nearest){
  mission(u,1);target(u,nearest);destination(u,nearest);
  target_stats[1]++;combat_stats[airborne?0:1]++;
 }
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
 goal=P(u,0x2b4);if(!goal||!BYTE(goal,0x90))return 0;
 for(v=P(t,0x54),i=0;v&&i<128;v=P(v,0x5d8),i++){if(eligible(v,h)){xs[n]=I(v,0x9c);ys[n]=I(v,0xa0);n++;}}
 if(n<10)return 0;
 {int held=0;for(i=0;i<2048;i++)if(states[i].oldteam==t&&states[i].rally&&states[i].until>f)held++;if(held>=n/3)return 0;}
 {int cx=0,cy=0;for(i=0;i<n;i++){cx+=xs[i];cy+=ys[i];}cx/=n;cy/=n;dx=I(goal,0x9c)-cx;dy=I(goal,0xa0)-cy;}
 scale=absn(dx)>absn(dy)?absn(dx):absn(dy);if(!scale)return 0;dx=dx*256/scale;dy=dy*256/scale;
 for(i=0;i<n;i++)ps[i]=(xs[i]*dx+ys[i]*dy)/256;
 for(i=1;i<n;i++){int a=ps[i];j=i;while(j&&ps[j-1]>a){ps[j]=ps[j-1];j--;}ps[j]=a;}
 median=ps[n/2];spread=ps[n*9/10]-ps[n/10];ownp=(I(u,0x9c)*dx+I(u,0xa0)*dy)/256;regroup_stats[0]++;
 if(spread<3072||ownp<median+1024)return 0;regroup_stats[1]++;
 /* Do not halt tanks already close to their combat target. */
 if(dist(u,goal)<3072){regroup_stats[5]++;return 0;}
 for(i=-2;i<=2;i++)for(j=-2;j<=2;j++){int x=I(u,0x9c)+i*512,y=I(u,0xa0)+j*512,open=0,a,b;void*c;
  if((x-I(u,0x9c))*dx+(y-I(u,0xa0))*dy>512*256)continue;
  c=cellat(x,y,I(u,0xa4));if(!pass(u,c))continue;
  for(a=-2;a<=2;a++)for(b=-2;b<=2;b++)open+=pass(u,cellat(x+a*256,y+b*256,I(u,0xa4)));
  if(open>=20&&open>bscore){bscore=open;best=c;bx=x;by=y;}
 }
 if(!best){regroup_stats[2]++;return 0;}
 s->oldteam=t;s->teamid=I(t,0x10);s->rally=1;s->until=f+450;s->cell=best;s->rx=bx;s->ry=by;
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
   target(u,live(s->jam_last_target)?s->jam_last_target:0);mission(u,s->jam_mission);destination(u,s->jam_last_destination);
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
 target(u,0);mission(u,2);destination(u,jam_cell);s->jam_until=f+120;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_anchor_x=x;s->jam_anchor_y=y;jam_stats[1]++;return 1;
}
void __cdecl tick(void*u){
 int f=*(int*)0xa8ed84,i,n,healthy=0,near=0,retiring=0,maxhp,dx,dy,scale,xyz[3],cx,cy,k;void*h,*enemy,*cover=0,*cell=0;State*s;
 if(*(int*)0xa8b238!=5)return;
 h=P(u,0x21c);if(!h||BYTE(h,0x1ec)||BYTE(h,0x1ed)||(P(u,0)!=(void*)0x7f5c70&&P(u,0)!=(void*)0x7eb058)||!BYTE(u,0x90)||BYTE(u,0x81)||I(u,0x6c)<=0)return;
 if(f<previous_frame){for(i=0;i<2048;i++)states[i].unit=0;}previous_frame=f;
 if(!eligible(u,h))return;
 if(specialMission(u)){combat_stats[11]++;return;}
 stats[6]=f;stats[7]=0x57415743;s=state(u,f);if(!s)return;
 if(I(u,0x6c)<s->hp)s->hit=f;s->hp=I(u,0x6c);
 if((f+I(u,0x10))%4)return;stats[0]++;
 if(unjam(u,h,s,f))return;
 if(s->until>f){
  if(s->rally&&s->until-f<360){int count=0,close=0,tc=*(int*)0x8b40f8;void**td=*(void***)0x8b40ec;
   if(tc>0&&tc<4096)for(i=0;i<tc;i++)if(td[i]==s->oldteam){void*v=P(td[i],0x54);int z;for(z=0;v&&z<128;z++,v=P(v,0x5d8))if(eligible(v,h)){count++;if(absn(I(v,0x9c)-s->rx)+absn(I(v,0xa0)-s->ry)<2048)close++;}break;}
   if(!count||close*100>=count*70)s->until=f;
  }
  if(s->rally&&f-s->hit<30)s->until=f;
  if(s->until>f){target(u,0);mission(u,2);destination(u,s->cell);return;}
 }
 if(s->until){s->until=0;s->cooldown=f+450;destination(u,0);target(u,0);mission(u,5);
  if(s->teamid){int tc=*(int*)0x8b40f8;void**td=*(void***)0x8b40ec;if(tc>0&&tc<4096)for(i=0;i<tc;i++){void*t=td[i];if(t==s->oldteam&&I(t,0x10)==s->teamid&&P(t,0x2c)==h){((int(__thiscall*)(void*,void*,int))0x6ea500)(t,u,1);break;}}s->teamid=0;}
  mission(u,15);if(s->rally){regroup_stats[4]++;s->rally=0;s->cooldown=f+180;}else stats[2]++;return;}
 if(!s->kiteuntil&&!s->tactical&&regroup(u,h,s,f))return;
 /* Wounded units may finish an existing engagement or defend a detour. */
 int wounded=I(u,0x6c)*100<=I(unit_type(u),0xa0)*40&&f-s->hit<=45;
 if(!s->kiteuntil&&(!wounded||s->tactical==-1)&&tactical(u,h,s,f))return;
 if((!wounded||s->kiteuntil||s->tactical>0)&&kite(u,h,s,f))return;
 maxhp=I(unit_type(u),0xa0);
 if(I(u,0x6c)*100>maxhp*40||f-s->hit>45||f<s->cooldown)return;
 if(I(u,0xac)!=1&&I(u,0xac)!=15&&I(u,0xac)!=2)return;
 enemy=P(u,0x2b4);if(!enemy||!BYTE(enemy,0x90)||I(enemy,0x6c)<=0)return;
 n=*(int*)0xa8ec88;if(n<0||n>32768)return;
 for(i=0;i<n;i++){void*v=(*(void***)0xa8ec7c)[i];int j;if(!eligible(v,h)||dist(u,v)>2048)continue;near++;
  {U slot=((U)I(v,0x10))&2047;for(j=0;j<2048;j++){State*vs=states+((slot+j)&2047);if(!vs->unit){j=2048;break;}if(vs->unit==v&&vs->id==I(v,0x10)){if(vs->until>f)retiring++;else j=2048;break;}}}
  if(v!=u&&I(v,0x6c)*100>=I(unit_type(v),0xa0)*65&&j==2048){healthy++;if(!cover||dist(v,enemy)<dist(cover,enemy))cover=v;}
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
 s->until=f+150;s->cell=cell;stats[1]++;
 if(P(u,0x5d4)){void*t=P(u,0x5d4);s->oldteam=t;s->teamid=I(t,0x10);((void(__thiscall*)(void*,void*,int,int))0x6ea870)(t,u,-1,0);}
 target(u,0);mission(u,2);destination(u,cell);
}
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
