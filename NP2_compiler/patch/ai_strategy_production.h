// Use the same victim for the reinforcement order and the ally's build bias.
static Plan *emergencyPlan(Plan *p,void *h,int f){
    if(crisis(p,f))return crisis(p,f)>=2?p:0;
    if(p->alarm || !p->reliefHouse || p->reliefUntil<=f)return 0;
    Plan *r=plans+p->reliefHouse-1;
    return r->owner && crisis(r,f)>=2 && inAlliance(h,r->owner)?r:0;
}
static Threat *localThreats(Plan *request,void *h,Plan *p,int f){
    if(p->emergencyCensus>f)return p->localMix;
    p->emergencyCensus=f+32;
    zeroBlock(p->localMix,sizeof(p->localMix));
    for(int i=0,n=techCount();i<n;i++){
        void *v=item(i);
        if(!alive(v)||!hostile(h,v)||distance2(request->lossX,request->lossY,v)>radius2(24*256))continue;
        int k=kindOf(v);
        if((k!=1&&k!=2&&k!=15)||!visible(v,h))continue;
        Threat &t=p->localMix[air(v)?0:k==15?2:1];
        t.count++;
        if(I(v,0x6c)>t.strength){t.strength=I(v,0x6c);t.armor=I(unit_type(v),0x9c);}
    }
    return p->localMix;
}
static int readiness(Threat *mix,const Fit &fit){
    int a=mix[0].count,b=mix[1].count,c=mix[2].count;
    if(!a&&!b&&!c)return -1;
    if(!fit.armed)return 0;
    int match=((fit.air/fit.armed)*a+(fit.armor/fit.armed)*b+
               (fit.infantry/fit.armed)*c)/(a+b+c);
    if(!match)return 0;
    int load=clamp(fit.armed,0,fit.seats);
    int value=fit.value/fit.armed+clamp(fit.firepower/fit.armed/4,0,65)
              +clamp(fit.armed,1,32)*3+clamp(load,0,12)*5;
    return clamp(match,1,150)*(40+value)/100;
}

// Only run on the native idle-factory path. Never replace a queued order,
// create an object, change a production index or debit funds ourselves.
extern "C" void *__cdecl emergencyProduct(void *building){
    void *h=P(building,0x21c);
    if(!gameModeAI() || !computer(h) || P(building,0x524) || !alive(building))return 0;
    int f=*(int*)0xa8ed84;
    syncFrame(f);
    Plan *p=planFor(h);
    int level=crisis(p,f);
    Plan *request=level?p:emergencyPlan(p,h,f);
    if(!request)return 0;
    void *bt=P(building,0x520);
    if(!bt || BYTE(bt,0xcce))return 0;
    int kind=I(bt,0xeb8);
    void *array=kind==16?(void*)0xa8e348:kind==40?(void*)0xa83ce0:kind==3?(void*)0xa8b218:0;
    if(!array || !P(array,4) || I(array,16)<=0 || I(array,16)>4096)return 0;
    if(kind==3 && !((B(__thiscall*)(void*))0x65adc0)(building))return 0;
    void *wallet=(B*)h+0x24;
    int money=((int(__stdcall*)(void*))VT(wallet,0x18))(wallet);
    if(money<=10)return 0;
    State *bs=state(building,f);
    if(!bs || bs->loadNext>f)return 0;
    bs->loadNext=f+24;
    Threat *mix=localThreats(request,h,p,f);
    int best=0;
    void *choice=0;
    for(int i=0;i<I(array,16);i++){
        void *type=((void**)P(array,4))[i];
        if(!type || BYTE(type,0xcce) || I(type,0x634)<0 || I(type,0x610)<=0)continue;
        Fit fit={};
        evaluateUnit(mix,type,1,fit);
        int score=readiness(mix,fit);
        if(score<=best)continue;
        int cost=((int(__thiscall*)(void*,void*))VT(type,0x84))(type,h);
        if(cost<=0 || cost>money)continue;
        if(((int(__thiscall*)(void*,void*,int,int))0x4f7870)(h,type,0,0)!=1)continue;
        if(!((void*(__thiscall*)(void*,int,int,int,void*))VT(type,0x94))(type,1,1,1,h))continue;
        best=score;choice=type;
    }
    if(choice)defense_stats[kind==16?0:kind==40?1:2]++;
    return choice;
}
extern "C" __declspec(naked) void factory_hook(void){__asm{
    mov eax,04fbd80h
    call eax
    test eax,eax
    jnz ready
    pushad
    push esi
    call emergencyProduct
    add esp,4
    mov dword ptr [esp+28],eax
    popad
ready:
    push 0450332h
    ret
}}
