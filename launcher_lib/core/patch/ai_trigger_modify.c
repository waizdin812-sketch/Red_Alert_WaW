/* Deterministic skirmish AI ground-combat controller.
 * Native unit update, movement, damage and production remain authoritative. */
typedef unsigned int U;
typedef unsigned char B;
#define I(p,o) (*(int*)((B*)(p)+(o)))
#define P(p,o) (*(void**)((B*)(p)+(o)))
#define BYTE(p,o) (*((B*)(p)+(o)))
typedef struct {int id, seen, hp, hit, until, cooldown, teamid, rally, rx,ry, tactical, tactuntil, tactnext, kiteid, kiteuntil, pursuit;
 int jam_sample,jam_elapsed,jam_orders,jam_path,jam_x,jam_y,jam_anchor_x,jam_anchor_y,jam_mission,jam_until;
 void *unit,*cell,*oldteam,*kitecell,*jam_cell,*jam_target,*jam_destination,*jam_last_target,*jam_last_destination; } State;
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
 return P(u,0)==(void*)0x7eb058||(category>=3&&category<=6);
}
static State* state(void*u,int f){
 U slot=((U)I(u,0x10))&2047; int k;
 for(k=0;k<2048;k++){State*s=states+((slot+k)&2047);
  if(s->unit==u&&s->id==I(u,0x10)){s->seen=f;return s;}
  if(!s->unit||f-s->seen>900){s->unit=u;s->id=I(u,0x10);s->seen=f;s->hp=I(u,0x6c);s->hit=-1000;s->until=0;s->cooldown=0;s->cell=0;s->teamid=0;s->rally=0;s->oldteam=0;s->tactical=0;s->tactuntil=0;s->tactnext=0;s->kiteid=0;s->kiteuntil=0;s->kitecell=0;s->pursuit=0;
   s->jam_sample=f;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_x=I(u,0x9c);s->jam_y=I(u,0xa0);s->jam_anchor_x=s->jam_x;s->jam_anchor_y=s->jam_y;s->jam_mission=I(u,0xac);s->jam_until=0;s->jam_target=P(u,0x2b4);s->jam_destination=P(u,0x5a4);s->jam_last_target=s->jam_target;s->jam_last_destination=s->jam_destination;return s;}
 }return 0;
}
static void mission(void*u,int m){((void(__thiscall*)(void*,int))(*(U*)(*(U*)u+0x1f0)))(u,m);}
static void target(void*u,void*t){((void(__thiscall*)(void*,void*))(*(U*)(*(U*)u+0x3c8)))(u,t);}
static void destination(void*u,void*c){((void(__thiscall*)(void*,void*,int))(*(U*)(*(U*)u+0x480)))(u,c,1);}
static void* cellat(int x,int y,int z){int xyz[3];xyz[0]=x;xyz[1]=y;xyz[2]=z;return ((void*(__thiscall*)(void*,int*))0x565730)((void*)0x87f7e8,xyz);}
static int pass(void*u,void*c){int v;if(!c)return 0;v=((int(__thiscall*)(void*,void*,int,int,void*,int))(*(U*)(*(U*)u+0x1ac)))(u,c,-1,-1,0,0);return v==0||v==2;}
static int live(void*v){int i,n=*(int*)0xa8ec88;if(!v||n<0||n>32768)return 0;for(i=0;i<n;i++)if((*(void***)0xa8ec7c)[i]==v)return BYTE(v,0x90)&&!BYTE(v,0x81)&&I(v,0x6c)>0;return 0;}
static void* byid(int id){int i,n=*(int*)0xa8ec88;if(n<0||n>32768)return 0;for(i=0;i<n;i++){void*v=(*(void***)0xa8ec7c)[i];if(v&&I(v,0x10)==id&&BYTE(v,0x90)&&!BYTE(v,0x81)&&I(v,0x6c)>0)return v;}return 0;}
/* Native auto-target filtering owns legality/visibility/alliance checks.
 * A bounded local interception overrides distant pursuit before damage occurs.
 * Never change team membership or manufacture a target through fog. */
static int legal(void*u,void*v,void*h){int e,threat=0;if(!live(v)||!P(v,0x21c))return 0;
 if(((B(__thiscall*)(void*,int))0x4f9a10)(h,I(P(v,0x21c),0x30)))return 0;
 if(!((B(__thiscall*)(void*,int,int,int,void*,int*,int,void*))0x6f7ca0)(u,0x38,-1,32768,v,&threat,-1,(B*)u+0x9c))return 0;
 e=((int(__thiscall*)(void*,void*,int,int))(*(U*)(*(U*)u+0x3c0)))(u,v,((int(__thiscall*)(void*,void*))(*(U*)(*(U*)u+0x2e4)))(u,v),1);return e>=0&&e!=5&&e!=6&&e!=9;
}
static int weaponrange(void*u,void*v){int w=((int(__thiscall*)(void*,void*))(*(U*)(*(U*)u+0x2e4)))(u,v);void*p=((void*(__thiscall*)(void*,int))(*(U*)(*(U*)u+0x3f8)))(u,w);return p&&P(p,0)?I(P(p,0),0xb4):0;}
static int distance2(int x,int y,void*v){int dx=(x-I(v,0x9c))/16,dy=(y-I(v,0xa0))/16;return dx*dx+dy*dy;}
/* Stop the locomotor as well as the old pursuit destination. Merely changing
 * Target leaves the old move order alive and drives tanks into the tower. */
static void haltfire(void*u,void*v){destination(u,0);((B(__thiscall*)(void*))(*(U*)(*(U*)u+0x500)))(u);if(I(u,0xac)!=1)mission(u,1);if(P(u,0x2b4)!=v)target(u,v);kite_stats[1]++;}
static int safer(void*u,void*h,int x,int y){int i,n=*(int*)0xa8ec88;if(n<0||n>32768)return 0;for(i=0;i<n;i++){void*v=(*(void***)0xa8ec7c)[i];int r,before,after;if(!v||v==u||!BYTE(v,0x90)||BYTE(v,0x81)||I(v,0x6c)<=0||dist(u,v)>6144||!P(v,0x21c))continue;if(((B(__thiscall*)(void*,int))0x4f9a10)(h,I(P(v,0x21c),0x30)))continue;if(!legal(u,v,h))continue;r=weaponrange(v,u)/16;if(r<=0||r>512)continue;before=distance2(I(u,0x9c),I(u,0xa0),v);after=distance2(x,y,v);if(after<(r+12)*(r+12)&&after<before)return 0;}return 1;}
static int kite(void*u,void*h,State*s,int f){void*v=P(u,0x2b4);int r,d,dx,dy,scale,i;
 if(s->kiteuntil){v=byid(s->kiteid);if(!v||!legal(u,v,h)){s->kiteuntil=0;destination(u,0);mission(u,15);return 0;}
  r=weaponrange(u,v);d=distance2(I(u,0x9c),I(u,0xa0),v);
  if(f<s->kiteuntil&&d<((r-128)/16)*((r-128)/16))return 1;
  s->kiteuntil=0;mission(u,1);target(u,v);destination(u,0);kite_stats[3]++;
 }
 if(I(u,0xac)!=1&&I(u,0xac)!=15)return 0;
 if(!live(v)||!legal(u,v,h))return 0;r=weaponrange(u,v);if(r<384||r>8192)return 0;
 kite_stats[0]++;d=distance2(I(u,0x9c),I(u,0xa0),v);
 /* A band avoids oscillating between move and fire on every simulation tick. */
 if(d<((r-448>128?r-448:128)/16)*((r-448>128?r-448:128)/16)){
  dx=I(u,0x9c)-I(v,0x9c);dy=I(u,0xa0)-I(v,0xa0);scale=absn(dx)>absn(dy)?absn(dx):absn(dy);if(!scale)return 0;
  for(i=0;i<9;i++){int side=(i%3-1)*256,step=512+(i/3)*256,x=I(u,0x9c)+(dx*step-dy*side)/scale,y=I(u,0xa0)+(dy*step+dx*side)/scale;void*c=cellat(x,y,I(u,0xa4));if(!c||!pass(u,c)||!safer(u,h,x,y))continue;
   s->kiteid=I(v,0x10);s->kiteuntil=f+45;s->kitecell=c;target(u,0);mission(u,2);destination(u,c);kite_stats[2]++;return 1;
  }kite_stats[4]++;
 }
 if(d<=((r-96)/16)*((r-96)/16)){haltfire(u,v);return 1;}
 return 0;
}
/* Finite pursuit corridor, ending at our firing distance from the old target.
 * Scale coordinates before squaring to keep map-sized integer math bounded. */
static int obstructs(void*u,void*old,void*v){
 int dx=(I(old,0x9c)-I(u,0x9c))/32,dy=(I(old,0xa0)-I(u,0xa0))/32;
 int vx=(I(v,0x9c)-I(u,0x9c))/32,vy=(I(v,0xa0)-I(u,0xa0))/32;
 int len=dx*dx+dy*dy,dot=vx*dx+vy*dy,r=weaponrange(v,u)/32,own=weaponrange(u,old)/32;
 int ex,ey,scale=absn(dx)>absn(dy)?absn(dx):absn(dy),reach;
 if(!len||!scale||r<=0||r>256||dot<=0||dot>=len)return 0;
 reach=scale-own;if(reach<=0)return 0;ex=dx*reach/scale;ey=dy*reach/scale;
 len=ex*ex+ey*ey;dot=vx*ex+vy*ey;if(!len)return 0;
 if(dot>=len){vx-=ex;vy-=ey;}else if(dot>0){vx-=ex*dot/len;vy-=ey*dot/len;}
 return vx*vx+vy*vy<=(r+8)*(r+8);
}
static int tactical(void*u,void*h,State*s,int f){void*old=P(u,0x2b4),*v=0;int i,n,resume=0;
 if(s->pursuit&&!byid(s->tactical)){void*p=byid(s->pursuit);s->tactuntil=0;s->tactnext=0;s->tactical=0;s->pursuit=0;if(p&&legal(u,p,h)){mission(u,1);target(u,p);destination(u,0);old=p;resume=1;target_stats[5]++;}else{destination(u,0);target(u,0);mission(u,15);target_stats[6]++;}}
 if(I(u,0xac)!=1&&I(u,0xac)!=15&&I(u,0xac)!=2)return 0;
 if(s->tactuntil>f){n=*(int*)0xa8ec88;if(n>0&&n<32768)for(i=0;i<n;i++){void*q=(*(void***)0xa8ec7c)[i];if(q&&I(q,0x10)==s->tactical){v=q;break;}}
  if(legal(u,v,h)&&dist(u,v)<=6144){if(old!=v){mission(u,1);target(u,v);destination(u,v);target_stats[2]++;}return 1;}
  s->tactuntil=0;target_stats[3]++;
 }
 if((!resume&&(f<s->tactnext||(f+I(u,0x10))%32))||!live(old))return 0;
 s->tactnext=f+32;target_stats[0]++;
 {int best=6145;n=*(int*)0xa8ec88;if(n>0&&n<32768)for(i=0;i<n;i++){void*q=(*(void***)0xa8ec7c)[i];int d;if(q==old||!q||P(q,0)!=(void*)0x7e3ebc)continue;d=dist(u,q);if(d>=best||!legal(u,q,h)||!obstructs(u,old,q))continue;best=d;v=q;}}
 if(!v){if(resume)destination(u,old);target_stats[4]++;return 0;}
 if(!s->pursuit)s->pursuit=I(old,0x10);s->tactical=I(v,0x10);s->tactuntil=f+120;mission(u,1);target(u,v);destination(u,v);target_stats[1]++;return 1;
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
 if(!jam_enabled)return 0;
 if(s->jam_until){
  jam_stats[4]++;
  if(f>=s->jam_until||!BYTE(u,0x90)||!P(u,0x21c)){
   target(u,live(s->jam_target)?s->jam_target:0);mission(u,s->jam_mission);destination(u,s->jam_destination);
   s->jam_until=0;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_last_target=t;s->jam_last_destination=d;
   s->jam_sample=f;s->jam_x=x;s->jam_y=y;s->jam_anchor_x=x;s->jam_anchor_y=y;jam_stats[2]++;return 0;
  }
  return 1;
 }
 if((m!=1&&m!=2)||(!t&&!d)){s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_sample=f;s->jam_x=x;s->jam_y=y;s->jam_anchor_x=x;s->jam_anchor_y=y;s->jam_mission=m;s->jam_last_target=t;s->jam_last_destination=d;return 0;}
 if(f-s->jam_sample<16)return 0;
 moved=absn(x-s->jam_x)+absn(y-s->jam_y);s->jam_path+=moved;
 if(moved>128){s->jam_elapsed+=16;}else s->jam_elapsed+=16;
 if(m!=s->jam_mission||t!=s->jam_last_target||d!=s->jam_last_destination){s->jam_orders++;jam_stats[5]++;}
 s->jam_mission=m;s->jam_last_target=t;s->jam_last_destination=d;s->jam_sample=f;s->jam_x=x;s->jam_y=y;
 jam_stats[0]++;
 dx=absn(x-s->jam_anchor_x);dy=absn(y-s->jam_anchor_y);
 if(s->jam_elapsed<900||s->jam_orders<3||!(dx+dy<1024||(s->jam_path>4096&&dx+dy<2048)))return 0;
 s->jam_target=t;s->jam_destination=d;s->jam_mission=m;s->jam_cell=0;
 seed=(U)I(u,0x10)*1664525u+(U)f*1013904223u+(U)I(h,0x30)*747796405u;
 for(k=0;k<16;k++){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;ox=(int)(seed%11)-5;seed=seed*1664525u+1013904223u;oy=(int)(seed%11)-5;if(absn(ox)+absn(oy)<5)continue;
  c=cellat(x+ox*256,y+oy*256,I(u,0xa4));if(!c||!pass(u,c))continue;s->jam_cell=c;break;}
 if(!s->jam_cell){jam_stats[3]++;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_anchor_x=x;s->jam_anchor_y=y;return 0;}
 target(u,0);mission(u,2);destination(u,s->jam_cell);s->jam_until=f+120;s->jam_elapsed=0;s->jam_orders=0;s->jam_path=0;s->jam_anchor_x=x;s->jam_anchor_y=y;jam_stats[1]++;return 1;
}
void __cdecl tick(void*u){
 int f=*(int*)0xa8ed84,i,n,healthy=0,near=0,retiring=0,maxhp,dx,dy,scale,xyz[3],cx,cy,k;void*h,*enemy,*cover=0,*cell=0;State*s;
 if(*(int*)0xa8b238!=5)return;
 h=P(u,0x21c);if(!h||BYTE(h,0x1ec)||BYTE(h,0x1ed)||(P(u,0)!=(void*)0x7f5c70&&P(u,0)!=(void*)0x7eb058)||!BYTE(u,0x90)||BYTE(u,0x81)||I(u,0x6c)<=0)return;
 if(f<previous_frame){for(i=0;i<2048;i++)states[i].unit=0;}previous_frame=f;
 if(!eligible(u,h))return;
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
 if(!s->kiteuntil&&regroup(u,h,s,f))return;
 /* Wounded withdrawal remains higher priority than tactical interception. */
 if(!s->kiteuntil&&(I(u,0x6c)*100>I(unit_type(u),0xa0)*40||f-s->hit>45))tactical(u,h,s,f);
 if((I(u,0x6c)*100>I(unit_type(u),0xa0)*40||f-s->hit>45)&&kite(u,h,s,f))return;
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
