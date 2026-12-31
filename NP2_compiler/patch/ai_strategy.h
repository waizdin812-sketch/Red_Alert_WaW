/* Native calls in this file use the NPSE 359 layout. Never write the
 * AITrigger, TaskForce, Script, a House flag or the engine's RNG here. */
struct Threat { int count, armor, strength; };
struct Dispatch { int unit, enemy, role, until; };
struct Plan {
    void *owner, *opponent;
    int nextReview, nextCensus, homeX, homeY, structures;
    int alarm, invaders, attack, attackUntil, dispatchedAt;
    int backup, backupUntil;
    // One stable preference per house, learned from the last completed
    // set of eligible country-specific formations, never the draw order.
    int drawFrame, style, examples[5];
    Threat mix[3]; // flying units including jumpjets, vehicles, infantry
    Dispatch orders[48];
    int reliefHouse, reliefX, reliefY, reliefLevel, reliefUntil, emergencyCensus;
    Threat localMix[3];
    int rescue, rescueAlt;
    int waveGoal, waveSize, waveNext, waveStart, waveEnd, partner, rallyX, rallyY;
    int members[24];
    int lost[3], expiry[3], severeUntil, lossX, lossY, killer;
    int threats[3], clearAt;


};
struct Loss { int frame, cost; };
static Plan plans[32];
static Loss dangerMap[32][64*64]; // 8x8 game cells, lazily decayed
static void *lastScenario;

static void syncFrame(int f) {
    void *scenario=*(void**)0xa8b230;
    if (f<previous_frame || scenario!=lastScenario) {
        // Erase all ephemeral orders on a new game or a rewind.
        for (int i=0;i<STATE_COUNT;i++) states[i].unit=0;
        zeroBlock(plans,sizeof(plans));
        zeroBlock(dangerMap,sizeof(dangerMap));
        indexFrame=-1;
        lastScenario=scenario;
    }
    previous_frame=f;
}
static Plan *planFor(void *h) {
    int idx=houseIndex(h);
    if (idx<0) return 0;
    Plan *p=plans+idx;
    if (p->owner!=h) {
        zeroBlock(p,sizeof(Plan));
        p->owner=h;
    }
    return p;
}
static int regionKey(int x,int y) {
    return clamp(x>>11,0,63)+64*clamp(y>>11,0,63);
}
static int danger(void *h,int x,int y,int f) {
    Loss &l=dangerMap[I(h,0x30)][regionKey(x,y)];
    return clamp(l.cost-(f-l.frame)/120,0,24);
}
static void remember(void *h,void *u,State *s,int f) {
    int x=I(u,0x9c),y=I(u,0xa0);
    int amount=s->hp-I(u,0x6c);
    if (amount<=0 || f-s->hit<12) return;
    int before=danger(h,x,y,f);
    Loss &l=dangerMap[I(h,0x30)][regionKey(x,y)];
    l.frame=f;
    l.cost=clamp(before+1+clamp(amount,0,1000000)*14/clamp(I(unit_type(u),0xa0),1,1000000),0,24);
    strategy_stats[13]++;
}
static int kindOf(void *t) {
    return ((int(__thiscall*)(void*))VT(t,0x2c))(t);
}
static int inAlliance(void *h,void *other) {
    return other && h!=other && ((B(__thiscall*)(void*,int))0x4f9a10)(h,I(other,0x30));
}
static int defending(void *u) {
    void *team=P(u,0x5d4);
    return team && P(team,0x24) && BYTE(P(team,0x24),0xf6);
}
static int hostileHouse(void *h,void *other) {
    return other && h!=other && P(other,0x34) && !BYTE(other,0x1f5)
           && !BYTE(P(other,0x34),0x1a6) && !inAlliance(h,other);
}
// Actual enemy destruction only. Do not infer casualties from missing
// buildings (sale, capture, deployment and limbo are not destruction).
static int crisis(Plan *p,int f) {
    if(p->clearAt && f>=p->clearAt)return 0;
    if(p->expiry[2]>f)return 3;
    if(p->severeUntil>f)return 2;
    return p->expiry[0]>f;
}
extern "C" void __cdecl noteLoss(void *victim,void *killer,void *type) {
    if(!gameModeAI() || !killer || !type || kindOf(victim)!=6)return;
    void *h=P(victim,0x21c);
    if(!computer(h) || !hostile(h,killer))return;
    int f=*(int*)0xa8ed84;
    syncFrame(f);
    Plan *p=planFor(h);
    for(int i=0;i<3;i++)if(p->expiry[i]>f && p->lost[i]==I(victim,0x10))return;
    for(int i=2;i;i--){
        p->lost[i]=p->lost[i-1];p->expiry[i]=p->expiry[i-1];
    }
    p->clearAt=0;
    p->reliefHouse=p->emergencyCensus=0;
    p->lost[0]=I(victim,0x10);p->expiry[0]=f+900;
    if(!BYTE(type,0x1706))p->severeUntil=f+900; // BuildingType::IsBaseDefense
    p->lossX=I(victim,0x9c);p->lossY=I(victim,0xa0);
    p->killer=I(killer,0x10);
    p->nextReview=p->nextCensus=0;
    p->rescue=p->rescueAlt=p->backup=p->backupUntil=0;
    zeroBlock(p->orders,sizeof(p->orders));
    for(int i=0;i<32;i++)if(plans[i].owner)
        plans[i].emergencyCensus=plans[i].nextReview=0;
    audit[0]=f;audit[1]=houseIndex(h);audit[2]=crisis(p,f);
}
// Immediately after GetType. Leave the launcher's kill counter at 702E44 intact.
extern "C" __declspec(naked) void loss_hook(void){__asm{
    pushfd
    pushad
    push eax
    push edi
    push esi
    call noteLoss
    add esp,12
    popad
    popfd
    mov cl,byte ptr [eax+0c9fh]
    push 0702e54h
    ret
}}
static void census(Plan *p,void *h,void *enemy,int f) {
    if (p->opponent==enemy && f<p->nextCensus) return;
    p->opponent=enemy;
    p->nextCensus=f+240;
    zeroBlock(p->mix,sizeof(p->mix));
    int n=techCount();
    for (int i=0;i<n;i++) {
        void *v=item(i);
        if (!alive(v) || (enemy ? P(v,0x21c)!=enemy : !hostile(h,v))) continue;
        int k=kindOf(v);
        if ((k!=1 && k!=2 && k!=15) || !visible(v,h)) continue;
        void *type=unit_type(v);
        if (!type || I(type,0xa0)<=0) continue;
        Threat &g=p->mix[air(v)?0:(k==15?2:1)];
        ++g.count;
        // Pick a real armor, so that extended armor IDs work as well.
        int strength=clamp(I(v,0x6c),1,1000000);
        if (strength>g.strength) { g.armor=I(type,0x9c); g.strength=strength; }
    }
    strategy_stats[8]++;
}
struct Fit { int total, armed, air, armor, infantry, artillery, firepower, value, carriers, seats; };
static int versus(void *gun,int armor) {
    // Normalize to 100 points. No firing, rolls, team edits or cost changes.
    return clamp(damageAgainst(gun,armor,100),0,160);
}
static void evaluateUnit(Threat *mix,void *type,int count,Fit &fit) {
        fit.total+=count;
        int aa=0,armor=0,inf=0,far=0,armed=0;
        int power=0;
        int slots=stageSlots(type);
        for (int slot=0;slot<slots;slot++) {
            // Type::GetWeapon(slot), as opposed to the live vehicle's
            // current passenger-dependent weapon used by shot().
            void *gun=P(type,0x898+28*slot);
            if (!gun || I(gun,0xa4)<=0 || !P(gun,0xa0) || BYTE(gun,0x144)) continue;
            void *proj=P(gun,0xa0);
            if (BYTE(proj,0x2a4)) {
                int v=mix[0].count ? versus(gun,mix[0].armor) : 100;
                if (v>aa) aa=v;
            }
            if (BYTE(proj,0x2a5)) {
                int a=versus(gun,mix[1].count?mix[1].armor:4);
                int b=versus(gun,mix[2].count?mix[2].armor:0);
                if (a>armor) armor=a;
                if (b>inf) inf=b;
                if (I(gun,0xb4)>=2048) far=1;
            }
            int rate=clamp(I(gun,0xa4),1,10000)*clamp(I(gun,0x9c),1,32)*32/clamp(I(gun,0xb0),1,3600);
            if(rate>power)power=rate;
            armed=1;
        }
        fit.firepower+=clamp(power,0,500)*count;
        fit.armed+=armed*count;
        fit.air+=aa*count;
        fit.armor+=armor*count;
        fit.infantry+=inf*count;
        fit.artillery+=far*count;
        // Include a hull once and count the weapons of its actual task force
        // separately. An empty bus alone cannot score as a combat team.
        int seats=BYTE(type,0x5e4)?clamp(I(type,0x5e0),0,32):0;
        if(seats){fit.carriers+=count;fit.seats+=seats*count;}
        if(armed || seats){
            int armorClass=I(type,0x9c);
            int durability=clamp(I(type,0xa0)/18,0,75);
            int price=clamp(I(type,0x610)/50,0,60);
            int tech=clamp(I(type,0x634),0,10)*3;
            fit.value+=(durability+price+tech+(armorClass==5?18:0)+far*10)*count;
        }
}
static void evaluateTeam(Threat *mix,void *team,Fit &fit) {
    if (!team) return;
    void *tf=P(team,0xe4);
    if (!tf || I(tf,0x9c)<1 || I(tf,0x9c)>6) return;
    for (int j=0;j<I(tf,0x9c);j++) {
        void *type=P(tf,0xa8+8*j);
        int count=clamp(I(tf,0xa4+8*j),0,64);
        if (!type || !count) continue;
        evaluateUnit(mix,type,count,fit);
    }
}
enum Specialty { MIXED, INTERCEPT, ARMOR, INFANTRY, SIEGE };
static int specialty(const Fit &fit) {
    if (!fit.armed) return MIXED;
    if (fit.air>=fit.armed*55) return INTERCEPT;
    if (fit.artillery*2>=fit.armed) return SIEGE;
    if (fit.armor-fit.infantry>=fit.armed*20) return ARMOR;
    if (fit.infantry-fit.armor>=fit.armed*20) return INFANTRY;
    return MIXED;
}
static void beginDraw(Plan *p,int f) {
    if (p->drawFrame==f) return;
    int peak=0,runnerUp=0,choice=MIXED;
    for (int i=1;i<=SIEGE;i++) {
        int n=p->examples[i];
        if (n>peak) { runnerUp=peak; peak=n; choice=i; }
        else if (n>runnerUp) runnerUp=n;
        p->examples[i]=0;
    }
    // A tie or a sparse pool provides no evidence for a new preference.
    if (peak>=2 && peak>runnerUp) p->style=choice;
    p->drawFrame=f;
}
static int counterFactor(int nAir,int nVehicle,int nInf,int aa,int ap,int inf) {
    int n=nAir+nVehicle+nInf;
    if (n<3) return 100;
    int airPressure=clamp((nAir*300)/n,0,100);
    int ground=nVehicle+nInf;
    int bias=ground ? ((nVehicle-nInf)*100/ground) : 0;
    // AA is a capability gap. On the ground reward matching armor
    // multipliers, while keeping mixed arms and alternatives affordable.
    int factor=100+(clamp(aa,0,100)-25)*airPressure/60;
    int quality=(ap*nVehicle+inf*nInf)/n;
    if (ground) factor+=(quality-70*ground/n)/3+(ap-inf)*bias/350;
    return clamp(factor,60,230);
}
static int lottery(int original,int percent) {
    if (original<=0 || original>=5000) return original;
    // 5000 is a sentinel: it empties the existing distribution.
    return clamp((original*clamp(percent,55,255)+50)/100,1,4999);
}
#include "ai_strategy_production.h"
extern "C" int __cdecl adaptWeight(int original,void *tr,void *h,void *enemy) {
    if (!gameModeAI() || !computer(h) || !tr || original<=0) return original;
    int f=*(int*)0xa8ed84;
    syncFrame(f);
    strategy_stats[0]++;
    Plan *p=planFor(h);

    if (original>=5000 || I(tr,0x98)==5 || I(tr,0x98)==6) {
        strategy_stats[7]++; return original;
    }
    if (!hostileHouse(h,enemy)) enemy=0;
    Plan *request=emergencyPlan(p,h,f);
    Threat *mix=request?localThreats(request,h,p,f):p->mix;
    if(!request)census(p,h,enemy,f);
    beginDraw(p,f);
    Fit fit={};
    void *main=P(tr,0xdc),*support=P(tr,0xe0);
    evaluateTeam(mix,main,fit);
    if (support!=main) evaluateTeam(mix,support,fit);
    int defense=BYTE(tr,0xd1) || (main && BYTE(main,0xf6));
    if(request){
        int score=readiness(mix,fit);
        if(score<0)return original;
        int high=crisis(request,f)==3;
        // Reduce the old lottery bias without overriding native eligibility.
        // Special priorities (>=5000) and superweapon triggers returned above.
        if(!score)return clamp(original/(high?16:5),1,4999);
        int weight=original/(high?8:3)+score*(high?6:3);
        if(high && !defense && score>=100)weight+=score*2;
        return clamp(weight,1,4999);
    }
    if(!fit.armed || fit.armed*2<fit.total) return original;
    int aa=fit.air/fit.armed, ap=fit.armor/fit.armed, inf=fit.infantry/fit.armed;
    int a=p->mix[0].count,b=p->mix[1].count,c=p->mix[2].count;
    int factor=counterFactor(a,b,c,aa,ap,inf);
    if (a && aa>=45 && factor>100) strategy_stats[2]++;
    if (b>c && ap>inf && factor>100) strategy_stats[3]++;
    if (c>b && inf>ap && factor>100) strategy_stats[4]++;
    if (p->alarm && defense && p->nextReview>=f) { factor+=35; strategy_stats[5]++; }
    // The author already specified the country's identity through its
    // exclusive triggers. Reinforce that preference without a country table.
    int style=specialty(fit);
    if (I(tr,0xa0)==1) {
        if (!defense && style!=MIXED) p->examples[style]++;
        if (factor>=90) {
            factor+=12;
            strategy_stats[6]++;
        }
    }
    if (style!=MIXED && p->style==style && factor>=100) {
        factor+=8;
        strategy_stats[19]++;
        strategy_stats[19+style]++;
    }
    if (!defense && p->backupUntil>f && p->backup) {
        factor+=aa>=40 || fit.artillery*2>=fit.armed ? 16 : 4;
        strategy_stats[18]++;
    }
    int r=lottery(original,factor);
    if (r!=original) {
        strategy_stats[1]++;
        audit[0]=f; audit[1]=houseIndex(h); audit[2]=houseIndex(enemy);
        audit[3]=a; audit[4]=b; audit[5]=c;
        audit[6]=aa; audit[7]=ap; audit[8]=inf;
        audit[9]=original; audit[10]=r; audit[11]=p->style;
        if (aa>=50 && a>0 && r>original) {
            audit[17]=f; audit[18]=I(h,0x30);audit[19]=a;
            audit[20]=aa; audit[21]=original; audit[22]=r;
            audit[23]=I(main?main:support,0x98);
        }
    }
    return r;
}

// 0x6F0C6C, just after the original condition test and double->int
// conversion. At entry ESI=trigger, EAX=weight, [esp+14h]=owner,
// [esp+20h]=enemy. Preserve all registers except the original EDI/AL.
extern "C" __declspec(naked) void weight_hook(void) { __asm {
    pushfd
    pushad
    mov ebx,esp
    push dword ptr [ebx+044h]
    push dword ptr [ebx+038h]
    push esi
    push eax
    call adaptWeight
    add esp,16
    mov dword ptr [esp],eax
    popad
    popfd
    mov al,byte ptr [esp+013h]
    push 06f0c72h
    ret
}}

// A coalition shares a short-lived contact, never TeamType IDs or script
// positions. The sender has to be attacking beyond its own perimeter.
static int allyContact(Plan *p,void *h,int f) {
    int best=0,score=-2147483647;
    for (int i=0;i<32;i++) {
        Plan &a=plans[i];
        if (!a.attack || a.attackUntil<=f || i==I(h,0x30)) continue;
        int n=*(int*)0xa80238;
        if (n<=i || n>64 || !*(void***)0xa8022c) continue;
        void *ally=(*(void***)0xa8022c)[i];
        if (ally!=a.owner || !computer(ally) || !inAlliance(h,ally)) continue;
        void *v=byid(a.attack);
        if (!v || !hostile(h,v) || !visible(v,h)) continue;
        int d=distance2(p->homeX,p->homeY,v);
        int rank=20000000-d+(p->backup==a.attack?1000000:0);
        if (kindOf(v)==6) rank+=2000000;
        if (p->attack==a.attack) rank+=8000000;
        if (rank>score) { score=rank; best=a.attack; }
    }
    return best;
}
static int available(void *u,void *h,int f) {
    int m=I(u,0xac);
    if ((m!=5 && m!=11 && m!=15) || P(u,0x5a4) || P(u,0x2b4)) return 0;
    if (P(u,0x5d4) && !defending(u)) return 0;
    if (attachedVehicle(u) || !eligible(u,h) || specialMission(u) || air(u)) return 0;
    State *s=state(u,f,0);
    return !s || (!s->marchHouse && !s->tactical && !s->aid && !s->returnUntil && !s->until &&
                  !s->jam_until && !s->kiteuntil && !s->resetUntil && f>=s->aidNext);
}
// Rebuild from live structures so a base that has lost its last combat
// unit can still request help. Only send troops against a common enemy.
static void *allyEmergency(Plan *p,void *h,int n,void **alternate,int f) {
    int count=*(int*)0xa80238;
    void **houses=*(void***)0xa8022c;
    if(!houses || count<2 || count>32)return 0;
    int best=0;
    void *result=0;
    for(int i=0;i<count;i++) {
        void *ally=houses[i];
        if(!computer(ally) || !inAlliance(h,ally))continue;
        Plan *request=planFor(ally);
        int level=crisis(request,*(int*)0xa8ed84);
        int x=0,y=0,buildings=0,ax=0,ay=0;
        for(int j=0;j<n;j++){
            void *v=item(j);
            if(!alive(v)||P(v,0x21c)!=ally||kindOf(v)!=6)continue;
            if(!buildings){ax=I(v,0x9c);ay=I(v,0xa0);}
            if(distance2(ax,ay,v)>radius2(5120))continue;
            x+=I(v,0x9c);y+=I(v,0xa0);
            if(++buildings==64)break;
        }
        if(level>=2){x=request->lossX;y=request->lossY;}
        else if(buildings){x/=buildings;y/=buildings;}
        else continue;
        int enemies=0,attacking=0,ranks[2]={0,0};
        void *choice[2]={0,0};
        Neighbors area(x,y,18*256);
        while(void *v=area.take()){
            int d=distance2(x,y,v);
            if(d>radius2(18*256)||!hostile(h,v)||!hostile(ally,v)||!visible(v,h))continue;
            int k=kindOf(v);
            if(k!=1 && k!=2 && k!=15)continue;
            void *t=P(v,0x2b4);
            int direct=live(t)&&P(t,0x21c)==ally&&kindOf(t)==6;
            if(level<2 && !direct && d>radius2(12*256))continue;
            if(!armedThreat(v))continue;
            ++enemies;
            if(direct)attacking+=I(t,0x6c)<I(unit_type(t),0xa0)/2?2:1;
            int lane=air(v),score=100000-d+direct*120000;
            if(score>ranks[lane]){choice[lane]=v;ranks[lane]=score;}
        }
        if(!enemies || (level<2 && enemies<3 && attacking<2))continue;
        int severity=enemies+attacking*3+level*1000;
        if(severity>best){
            int lane=ranks[1]>ranks[0];
            result=choice[lane];*alternate=choice[!lane];best=severity;
            if(level>=2){
                p->reliefHouse=houseIndex(ally)+1;p->reliefLevel=level;
                p->reliefX=x;p->reliefY=y;p->reliefUntil=f+96;
            }
        }
    }
    return result;
}
// A wave is a paired order, not a native TeamClass. Keep the original
// memberships, validate object IDs on every review and do not use the RNG.
enum { MIN_WAVE=10, MAX_WAVE=24 };
static int waveMission(void *v) {
    int m=I(v,0xac);
    return m==1 || m==2 || m==5 || m==11 || m==15;
}
static int waveCandidate(void *v,Plan *p,void *goal,int f) {
    if (!alive(v) || P(v,0x21c)!=p->owner ||
        (P(v,0)!=(void*)0x7f5c70 && P(v,0)!=(void*)0x7eb058) ||
        !waveMission(v) || attachedVehicle(v) || P(v,0x11c) || P(v,0x2e4) ||
        !eligible(v,p->owner) || specialMission(v) || air(v) ||
        I(v,0x6c)*2<I(unit_type(v),0xa0))return 0;
    State *s=state(v,f,0);
    if(s && (s->marchHouse || s->aid || s->tactical || s->kiteuntil || s->until || s->jam_until ||
             s->returnUntil || s->resetUntil || f-s->hit<60))return 0;
    void *old=P(v,0x2b4);
    if(old && old!=goal)return 0;
    if(I(v,0xac)==2 && P(v,0x5a4) && kindOf(P(v,0x5a4))!=11 && P(v,0x5a4)!=goal)return 0;
    Shot gun;
    return shot(v,goal,&gun);
}
static int collectWave(Plan *p,void *goal,int f,int n) {
    int count=0,kept=0;
    for(int j=0;j<n && count<MAX_WAVE;j++){
        void *v=item(j);
        if(!alive(v)||P(v,0x21c)!=p->owner ||
           distance2(p->homeX,p->homeY,v)>radius2(26*256) ||
           !waveCandidate(v,p,goal,f))continue;
        if(kept<2 && distance2(p->homeX,p->homeY,v)<=radius2(14*256)){kept++;continue;}
        p->members[count++]=I(v,0x10);
    }
    return kept==2?count:0;
}
static void endWave(Plan *p,int f) {
    p->waveGoal=0;p->waveSize=0;p->waveStart=0;p->waveNext=f+360;
}
static int waveReady(Plan *p,void *goal,int f){
    int count=0;
    for(int j=0;j<p->waveSize;j++){
        void *v=byid(p->members[j]);
        if(waveCandidate(v,p,goal,f) && distance2(p->rallyX,p->rallyY,v)<=radius2(13*256))++count;
    }
    return count>=MIN_WAVE && 3*count>=2*p->waveSize;
}
static void coordinate(Plan *p,int f,int n){
    int count=*(int*)0xa80238;
    void **houses=*(void***)0xa8022c;
    if(!houses || count<2 || count>32)return;
    void *h=p->owner;
    if(p->waveGoal){
        Plan *a=plans+p->partner;
        void *v=byid(p->waveGoal);
        if(a->waveGoal!=p->waveGoal || a->partner!=houseIndex(h) ||
           p->partner>=count || houses[p->partner]!=a->owner || !computer(a->owner) ||
           !inAlliance(h,a->owner) || !v || !hostile(h,v) || !hostile(a->owner,v) ||
           crisis(p,f) || crisis(a,f) || p->rescue || a->rescue || p->invaders>=3 || a->invaders>=3 ||
           p->waveEnd<=f || a->structures<2){
            if(a->partner==houseIndex(h) && a->waveGoal==p->waveGoal)endWave(a,f);
            endWave(p,f);return;
        }
        if(!p->waveStart && f>=p->waveNext && waveReady(p,v,f) && waveReady(a,v,f)){
            p->waveStart=a->waveStart=f+8;
            p->waveEnd=a->waveEnd=f+1800;
            strategy_stats[35]++;
            strategy_stats[37]=p->waveSize;strategy_stats[38]=a->waveSize;strategy_stats[39]=p->waveGoal;
        }
        return;
    }
    if(crisis(p,f) || f<p->waveNext || p->alarm || p->rescue || f<600)return;
    p->waveNext=f+120;
    for(int i=0;i<count;i++){
        void *ally=houses[i];
        if(!computer(ally)||!inAlliance(h,ally)||houseIndex(ally)!=i)continue;
        Plan *a=plans+i;
        if(crisis(a,f) || a->owner!=ally || a->structures<2 || a->alarm || a->rescue || a->waveGoal ||
           a->waveNext>f+120 || a->nextReview<f-64)continue;
        void *goal=0;int best=2147483647;
        for(int j=0;j<n;j++){
            void *v=item(j);
            if(!alive(v)||kindOf(v)!=6 || !hostile(h,v) || !hostile(ally,v) ||
               !visible(v,h) || !visible(v,ally))continue;
            int id=I(v,0x10);
            int rank=distance2(p->homeX,p->homeY,v)+distance2(a->homeX,a->homeY,v);
            if(p->attack==id)rank-=12000000;
            if(a->attack==id)rank-=12000000;
            if(rank<best){best=rank;goal=v;}
        }
        if(!goal)continue;
        int own=collectWave(p,goal,f,n);
        if(own<MIN_WAVE)continue;
        int other=collectWave(a,goal,f,n);
        if(other<MIN_WAVE)continue;
        for(int side=0;side<2;side++){
            Plan *q=side?a:p;
            q->partner=side?houseIndex(h):i;
            q->waveGoal=I(goal,0x10);q->waveSize=side?other:own;
            q->waveStart=0;q->waveNext=f+72;q->waveEnd=f+480;
            int dx=I(goal,0x9c)-q->homeX,dy=I(goal,0xa0)-q->homeY;
            int scale=clamp(absn(dx)+absn(dy),256,1000000);
            q->rallyX=q->homeX+dx*2048/scale;q->rallyY=q->homeY+dy*2048/scale;
        }
        strategy_stats[34]++;return;
    }
}
static int waveOrder(void *u,void *h,Plan *p,State *s,int f){
    if (!p)return 0;
    // A cancelled wave must release its march order before the next
    // reserve review. Never clear an intervening local engagement.
    if(s->waveEnemy && p->waveGoal!=s->waveEnemy){
        void *old=byid(s->waveEnemy);
        s->waveEnemy=0;
        if((p->alarm || p->rescue) && old && P(u,0x2b4)==old &&
           !s->tactical && !s->aid && waveMission(u)){
            target(u,0);destination(u,0);mission(u,5);
        }
    }
    if(!p->waveGoal || p->waveEnd<=f || s->aid || s->returnUntil ||
       s->tactical || s->kiteuntil || s->until || s->resetUntil || s->jam_until ||
       !waveMission(u) || P(u,0x11c) || P(u,0x2e4))return 0;
    int idx=0;
    while(idx<p->waveSize && p->members[idx]!=s->id)idx++;
    if(idx==p->waveSize)return 0;
    void *goal=byid(p->waveGoal);
    if(!goal || !hostile(h,goal) || !visible(goal,h))return 0;
    if(!p->waveStart || f<p->waveStart){
        if(P(u,0x2b4) || f-s->hit<60)return 0;
        if(f>=s->waveRetry && distance2(p->rallyX,p->rallyY,u)>radius2(4*256)){
            int off=(idx+f/60)%24;
            void *c=cellat(p->rallyX+(off%6-3)*256,p->rallyY+(off/6-2)*256,I(u,0xa4));
            if(pass(u,c)){mission(u,2);destination(u,c);}
            s->waveRetry=f+60;s->probeAt=f+96;s->stuck=0;
        }
        return 1;
    }
    if(s->waveStamp!=p->waveStart){s->waveStamp=p->waveStart;s->waveRetry=0;}
    if(f<s->waveRetry || P(u,0x2b4)==goal)return 0;
    void *old=P(u,0x2b4);
    Shot gun;
    if(old && live(old) && distance2(I(u,0x9c),I(u,0xa0),old)<radius2(14*256))return 0;
    if(!shot(u,goal,&gun))return 0;
    if(!s->waveRetry)strategy_stats[36]++;
    s->waveRetry=f+90;s->waveEnemy=p->waveGoal;
    s->probeAt=f+96;s->stuck=0;
    mission(u,1);target(u,goal);destination(u,goal);
    return 0;
}
static int mobilizable(void *v){
    int m=I(v,0xac);
    return (m==1||m==2||m==5||m==11||m==15||m==21||m==29) &&
           !P(v,0x11c) && !P(v,0x2e4) && !attachedVehicle(v);
}
// Rank the whole army once. Reserve a share of troops still near home.
static void reliefOrders(Plan *p,void *h,int n,int f,int sent,void *goal,void *alt){
    int cap=(p->reliefLevel==3?48:24)-sent;
    if(cap<=0)return;
    int near=0,count=0,rank[48];
    for(int i=0;i<n;i++){
        void *v=item(i);
        if(!alive(v)||!eligible(v,h)||!mobilizable(v)||specialMission(v)||air(v))continue;
        State *s=state(v,f,0);
        if(s && (s->marchHouse||s->until||s->aid||s->returnUntil||s->homeTarget||
                 s->kiteuntil||s->jam_until||s->resetUntil||s->aidNext>f))continue;
        int home=distance2(p->homeX,p->homeY,v)<=radius2(18*256);
        if(home)near++;
        if(!available(v,h,f) && (!P(v,0x5d4)||defending(v)))continue;
        Shot g;
        if(!canattack(v,goal,h,&g) && (!alt||!canattack(v,alt,h,&g)))continue;
        int q=clamp(g.power,1,5000)*80+g.range*4+clamp(I(v,0x6c),1,5000)*6-dist(v,goal)/3;
        int j=count;
        while(j && rank[j-1]<q){
            if(j<cap){rank[j]=rank[j-1];p->orders[j]=p->orders[j-1];}
            --j;
        }
        if(j==cap)continue;
        rank[j]=q;
        Dispatch &o=p->orders[j];
        o.role=4;o.unit=I(v,0x10);o.enemy=home;o.until=f+16;
        if(count<cap)count++;
    }
    int spare=near-clamp((near+4)/5,1,12);
    for(int j=0;j<count;j++)if(p->orders[j].enemy && --spare<0)p->orders[j].until=0;
}
static int fillCarrier(void*,void*,Plan*,State*,int);
static void review(Plan *p,void *h,int f) {
    if (!p || f<p->nextReview) return;
    p->reliefHouse=0;
    zeroBlock(p->orders,sizeof(p->orders));
    p->nextReview=f+56+(I(h,0x30)&7);
    int n=techCount(),count=0,x=0,y=0,buildings=0;
    // Anchor the defense on a cluster of buildings, not a mobile army.
    int ax=0,ay=0;
    for (int i=0;i<n;i++) {
        void *v=item(i);
        if (!alive(v) || P(v,0x21c)!=h || kindOf(v)!=6) continue;
        if (!buildings) { ax=I(v,0x9c); ay=I(v,0xa0); }
        buildings++;
        if (distance2(ax,ay,v)>radius2(5120)) continue;
        x+=I(v,0x9c); y+=I(v,0xa0);
        if (++count==64) break;
    }
    p->structures=count;
    int level=crisis(p,f);
    if(level){
        x=p->lossX;y=p->lossY;
        p->nextReview=f+16;
        zeroBlock(p->threats,sizeof(p->threats));
    }else if (count<2) { if(p->waveGoal)endWave(p,f);p->invaders=0;p->rescue=p->rescueAlt=p->alarm=p->attack=p->backup=0; return; }
    if(!level){x/=count; y/=count;}
    p->homeX=x; p->homeY=y;
    p->invaders=0;
    void *urgent=0,*front=0,*ground=0,*flying=0;
    int score=0,frontScore=0,groundScore=0,airScore=0;
    void *ready[64];
    int guards=0,onDuty=0,committed=0,rescuing=0;
    for (int i=0;i<n;i++) {
        void *v=item(i);
        if (!alive(v)) continue;
        int d=distance2(x,y,v);
        if (P(v,0x21c)==h) {
            if (P(v,0)!=(void*)0x7f5c70 && P(v,0)!=(void*)0x7eb058) continue;
            State *s=state(v,f,0);
            if(s && s->marchHouse){rescuing++;continue;}
            if (s && s->aid) { if (s->aidRole==1) onDuty++; else if (s->aidRole==3) rescuing++; else committed++; continue; }
            if (d<=radius2(18*256) && guards<48 && available(v,h,f)) ready[guards++]=v;
            void *t=P(v,0x5d4),*goal=P(v,0x2b4);
            if (!t || defending(v) || !live(goal) || !hostile(h,goal) ||
                !visible(goal,h) || d<radius2(11*256) || I(t,0x48)<2) continue;
            // Broadcast an actual front, not a distant object a team
            // happens to have acquired just outside its own base.
            int near=distance2(I(v,0x9c),I(v,0xa0),goal);
            if (near>radius2(24*256)) continue;
            int rank=(kindOf(goal)==6 ? 400 : 0)+clamp(I(t,0x48),1,32)*5+
                     (I(goal,0x10)==p->attack ? 300 : 0);
            if (rank>frontScore) { front=goal; frontScore=rank; }
        } else if (d<=radius2((level?24:15)*256) && hostile(h,v) && visible(v,h)) {
            int k=kindOf(v);
            if (k!=1 && k!=15 && k!=2) continue;
            // An unarmed decoy must not empty a garrison.
            if(!armedThreat(v))continue;
            ++p->invaders;
            int airborne=air(v);
            int rank=(level?180000:90000)+(level && I(v,0x10)==p->killer?80000:0)-d+(airborne?40000:0)+(I(v,0x10)==p->alarm?24000:0);
            if(level){
                int lane=airborne?0:k==15?2:1;
                void *old=byid(p->threats[lane]);
                if(!old || I(v,0x10)==p->killer ||
                   (I(old,0x10)!=p->killer && d<distance2(x,y,old)))p->threats[lane]=I(v,0x10);
            }
            if (airborne && rank>airScore) { airScore=rank; flying=v; }
            if (!airborne && rank>groundScore) { groundScore=rank; ground=v; }
            if (rank>score) { urgent=v; score=rank; }
        }
    }
    if (front) { p->attack=I(front,0x10); p->attackUntil=f+180; }
    else if (p->attackUntil<=f) p->attack=0;
    p->alarm=urgent?I(urgent,0x10):0;
    if (urgent) strategy_stats[9]++;
    if (level && urgent)p->clearAt=0;
    if (level && !urgent && !p->clearAt)p->clearAt=f+120;
    if(level>=2 && urgent){
        // Allocate seats before individual recalls consume idle infantry.
        for(int i=0;i<n;i++){
            void *v=item(i);
            if(!alive(v)||P(v,0x21c)!=h||P(v,0)!=(void*)0x7f5c70||I(v,0x114)||
               !openCarrier(v)||BYTE(unit_type(v),0xcce)||specialMission(v))continue;
            State *st=state(v,f);
            if(st)fillCarrier(v,h,p,st,f);
        }
    }
    if(level){
        p->rescue=p->rescueAlt=p->backup=p->backupUntil=0;
        if(p->waveGoal)coordinate(p,f,n);
        return;
    }
    int signal=allyContact(p,h,f);
    if (signal) {
        if (p->backup!=signal) strategy_stats[10]++;
        p->backup=signal; p->backupUntil=f+144;
    } else if (f>=p->backupUntil) p->backup=0;

    // Prefer spare units close to the front. Never take a defender out
    // of its team or leave a base short of its final two reserve units.
    void *alt=0,*rescue=urgent?0:allyEmergency(p,h,n,&alt,f);
    p->rescue=rescue?I(rescue,0x10):0;
    p->rescueAlt=alt?I(alt,0x10):0;
    coordinate(p,f,n);
    if(rescue && p->reliefHouse){
        reliefOrders(p,h,n,f,rescuing,rescue,alt);
        return;
    }
    if (p->waveGoal && !urgent && !rescue)return;
    if(rescue){urgent=rescue;ground=air(rescue)?alt:rescue;flying=air(rescue)?rescue:alt;}
    int role=rescue?3:(urgent?1:2);
    void *goal=urgent?urgent:byid(p->backup);
    if (!goal || !hostile(h,goal) || !visible(goal,h)) return;
    int home=guards;
    int slots=0,spare=0;
    if (rescue) {
        // Leave a last guard at home. Dispatch further waves while the
        // assault lasts, without detaching members of scripted attacks.
        spare=clamp(home-1,0,48);
        for(int j=0;j<n && guards<64;j++){
            void *v=item(j);
            if(!alive(v)||P(v,0x21c)!=h||distance2(x,y,v)<=radius2(18*256) ||
               (P(v,0)!=(void*)0x7f5c70 && P(v,0)!=(void*)0x7eb058) ||
               !available(v,h,f))continue;
            ready[guards++]=v;
        }
        slots=clamp(spare+guards-home,0,clamp(24-rescuing,0,24));
    } else if (urgent) {
        int keep=p->invaders>=4?0:(home>1?1:0);
        slots=clamp(1+p->invaders-onDuty,0,clamp(home-keep,0,6));
    } else {
        if (committed>=12 || f<p->dispatchedAt || !signal) return;
        int gx=I(goal,0x9c),gy=I(goal,0xa0);
        Neighbors nearFront(gx,gy,24*256);
        while (guards<64) {
            void *v=nearFront.take();
            if (!v) break;
            if (P(v,0x21c)!=h || distance2(x,y,v)<=radius2(18*256) ||
                distance2(gx,gy,v)>radius2(24*256) ||
                (P(v,0)!=(void*)0x7f5c70 && P(v,0)!=(void*)0x7eb058) ||
                P(v,0x5d4) || !available(v,h,f)) continue;
            ready[guards++]=v;
        }
        spare=clamp(home/2,0,8);
        slots=clamp(spare+guards-home,0,clamp(12-committed,0,8));
    }
    for (int k=0;k<slots;k++) {
        int best=-1,quality=-1;
        void *selected=goal;
        for (int i=0;i<guards;i++) {
            void *v=ready[i]; Shot gun;
            if (!v) continue;
            if ((role==2 || role==3) && i<home && !spare) continue;
            if (role==2 && I(v,0x6c)*2<I(unit_type(v),0xa0)) continue;
            void *enemy=goal;
            if (!canattack(v,enemy,h,&gun)) {
                if (!urgent) continue;
                // A single aircraft must not distract all ground defenders.
                enemy=urgent==flying?ground:flying;
                if (!enemy || !canattack(v,enemy,h,&gun)) continue;
            }
            int d=distance2(I(v,0x9c),I(v,0xa0),enemy);
            int vehicle=P(v,0)==(void*)0x7f5c70;
            if (role==2 && d>radius2(gun.range+(vehicle?120:80)*256)) continue;
            int q=1000000+clamp(gun.power,1,1000)+gun.range-dist(v,enemy);
            if (d<=radius2(gun.range)) q+=8000;
            if (role==2 && vehicle) q+=1024;
            if (enemy==goal) q+=2000;
            if (q>quality) { quality=q; best=i; selected=enemy; }
        }
        if (best<0) break;
        if (best<home && spare) --spare;
        Dispatch &d=p->orders[k];
        d.unit=I(ready[best],0x10); d.enemy=I(selected,0x10); d.role=role; d.until=f+16;
        ready[best]=0;
    }
}
// A simultaneous lock is stronger evidence than issuing a support order.
// Count it only if a different allied army still has a gun in range.
static int jointFire(void *h,void *v) {
    int x=I(v,0x9c),y=I(v,0xa0);
    Neighbors area(x,y,24*256);
    while (void *ally=area.take()) {
        void *owner=P(ally,0x21c);
        if (P(ally,0x2b4)!=v || !computer(owner) || !inAlliance(h,owner)) continue;
        Shot gun;
        if (shot(ally,v,&gun) &&
            nativeRange(ally,v,gun)) return 1;
    }
    return 0;
}
static void checkArrival(void *u,void *h,void *v,Shot &gun,State *s,int f) {
    if (P(u,0x2b4)!=v || (s->aidReached && (s->aidRole==1 || s->aidGroup))) return;
    if (!nativeRange(u,v,gun)) return;
    if (!s->aidReached) {
        strategy_stats[s->aidRole==3?33:(s->aidRole==1?24:25)]++;
        s->aidReached=1;
    }
    if (s->aidRole==2 && (f+s->id)%16==0 && jointFire(h,v)) {
        s->aidGroup=1;
        strategy_stats[26]++;
    }
}
static int assist(void *u,void *h,Plan *p,State *s,int f) {
    if (!p || s->until || s->jam_until || s->tactical || s->kiteuntil) return 0;
    int m=I(u,0xac);
    if (s->returnUntil) {
        if (m!=2 || f>=s->returnUntil || !P(u,0x5a4) || P(u,0x2b4) ||
            distance2(s->aidHomeX,s->aidHomeY,u)<radius2(512) || f-s->hit<=20) {
            s->returnUntil=0;
            if (m==2 && !P(u,0x2b4)) {
                destination(u,0);
                mission(u,s->chaseReturn && !defending(u)?15:5);
            }
            s->chaseReturn=0;
        }
        return s->returnUntil!=0;
    }
    if (s->aid) {
        void *v=byid(s->aid);
        int defend=s->aidRole==1;
        int other=P(u,0x2b4)!=v && live(P(u,0x2b4));
        Shot gun;
        if ((m!=1 && m!=2 && m!=5 && m!=15 && m!=11) ||
            (P(u,0x5d4) && !defending(u))) {
            s->aid=0; s->aidNext=f+120; return 0;
        }
        int relief=s->aidRole==3;
        int valid=v && canattack(u,v,h,&gun);
        // Advance on a living replacement instead of returning home
        // because the first vehicle in a column was killed en route.
        if (!defend && !p->alarm && !other && f<s->aidUntil &&
            (!valid || (relief && s->aid!=p->rescue && s->aid!=p->rescueAlt) ||
             (!relief && p->rescue))) {
            int replacement=p->rescue?p->rescue:(!relief?p->backup:0);
            void *next=byid(replacement);
            Shot fresh;
            if ((!next || !canattack(u,next,h,&fresh)) && p->rescue) {
                next=byid(p->rescueAlt);
            }
            if (next && next!=v && canattack(u,next,h,&fresh)) {
                v=next;gun=fresh;valid=1;s->aid=I(v,0x10);
                if(p->rescue){s->aidRole=3;relief=1;}
                s->aidTries=s->aidReached=s->aidGroup=0;s->issuedAt=f;
                mission(u,1);target(u,v);
            }
        }
        if (valid) checkArrival(u,h,v,gun,s,f);
        if (valid && f>=s->aidProgress) {
            int moved=absn(I(u,0x9c)-s->aidLastX)+absn(I(u,0xa0)-s->aidLastY);
            int firing=P(u,0x2b4)==v &&
                nativeRange(u,v,gun);
            s->aidBlocked=(moved<192 && !firing)?s->aidBlocked+1:0;
            s->aidLastX=I(u,0x9c);s->aidLastY=I(u,0xa0);s->aidProgress=f+64;
        }
        if (f>=s->aidUntil || !valid || s->aidBlocked>=2 ||
            (defend && distance2(s->aidHomeX,s->aidHomeY,v)>radius2(18*256)) ||
            (!defend && (p->alarm || (relief?!p->rescue:(p->backupUntil<=f && !s->aidReached))))) {
            if (s->aidBlocked>=2) strategy_stats[27]++;
            s->aid=0; s->aidNext=f+120;
            strategy_stats[16]++;
            if (other) return 0;
            target(u,0);
            if (distance2(s->aidX,s->aidY,u)>radius2(5*256)) {
                void *c=cellat(s->aidX,s->aidY,I(u,0xa4));
                if (c && pass(u,c)) {
                    s->aidHomeX=s->aidX;s->aidHomeY=s->aidY;
                    mission(u,2); destination(u,c); s->returnUntil=f+240; return 1;
                }
            }
            destination(u,0); mission(u,s->originMission); return 1;
        }
        // A new native combat order takes precedence. Never alternate
        // between an allied request and the team script each update.
        if (other || (!P(u,0x2b4) && s->aidTries && f>=s->issuedAt+48)) {
            s->aid=0; s->aidNext=f+180; s->tactnext=f+64;
            strategy_stats[28]++; return 0;
        }
        if (!P(u,0x2b4) && f>=s->issuedAt+48) {
            mission(u,1);target(u,v);s->issuedAt=f;s->aidTries=1;
        }
        return 0;
    }
    for (int k=0;k<48;k++) {
        Dispatch &a=p->orders[k];
        if (a.role==4 || a.unit!=s->id || a.until<f) continue;
        a.until=-1;
        void *goal=byid(a.enemy);Shot gun;
        if (!available(u,h,f) || !goal || !canattack(u,goal,h,&gun)) return 0;
        s->aid=a.enemy; s->aidRole=a.role; s->aidReached=0; s->originMission=m;
        s->aidX=I(u,0x9c); s->aidY=I(u,0xa0);
        s->aidHomeX=p->homeX; s->aidHomeY=p->homeY;
        s->aidUntil=f+(a.role==1?240:1200);
        s->aidProgress=f+64; s->aidLastX=s->aidX; s->aidLastY=s->aidY;
        s->aidBlocked=s->aidGroup=s->aidTries=0;
        s->issuedAt=f;
        mission(u,1); target(u,goal);
        if (!nativeRange(u,goal,gun))
            destination(u,goal);
        if (a.role==2) p->dispatchedAt=f+144;
        strategy_stats[a.role==3?32:(a.role==1?12:11)]++;
        audit[12]=f; audit[13]=I(h,0x30); audit[14]=a.role;
        audit[15]=s->id; audit[16]=a.enemy;
        checkArrival(u,h,goal,gun,s,f);
        return 0;
    }
    return 0;
}
