/* Retain team ownership. Only temporary orders and object IDs survive ticks. */
static void *approachCell(void *u,int x,int y){
    int offset=I(u,0x10)%25;
    for(int i=0;i<49;i++){
        int k=(offset+i)%49;
        void *cell=cellat(x+(k%7-3)*256,y+(k/7-3)*256,I(u,0xa4));
        if(pass(u,cell))return cell;
    }
    return 0;
}
static int enterRange(void *u,void *v,State *s,Shot &g,int f){
    if(g.shooter==u || nativeRange(u,v,g))return 0;
    if(distance2(I(u,0x9c),I(u,0xa0),v)<radius2(g.minrange))return 0;
    if(f<s->fortNext && P(u,0x5a4) && I(u,0xac)==2)return 1;
    int x=I(v,0x9c),y=I(v,0xa0);
    int dx=I(u,0x9c)-x,dy=I(u,0xa0)-y;
    int scale=clamp(absn(dx)+absn(dy),1,262144);
    int step=clamp(g.range-192,0,24000);
    void *cell=cellat(x+dx*step/scale,y+dy*step/scale,I(u,0xa4));
    if(!pass(u,cell))cell=approachCell(u,x,y);
    if(!cell)return 0;
    s->fortNext=f+40;defense_stats[4]++;
    target(u,0);mission(u,2);destination(u,cell);
    return 1;
}
static int fillCarrier(void *u,void *h,Plan *p,State *s,int f){
    if(f<s->loadNext || !mobilizable(u) || !p->alarm || crisis(p,f)<2)return 0;
    s->loadNext=f+24;
    int x=I(u,0x9c),y=I(u,0xa0),best=0;
    void *pick=0;
    Neighbors area(x,y,6*256);
    while(void *v=area.take()){
        if(P(v,0)!=(void*)0x7eb058 || P(v,0x21c)!=h || !alive(v) ||
           P(v,0x5d4)||P(v,0x11c)||P(v,0x2e4)||
           distance2(x,y,v)>radius2(6*256))continue;
        State *vs=state(v,f,0);
        if(vs && vs->loadNext>f)continue;
        if(!available(v,h,f)){
            // A native rescue order may win the same frame as the loss.
            // Only redirect an unteamed responder still outside firing range.
            void *goal=P(v,0x2b4);Shot g;
            if(!mobilizable(v)||specialMission(v)||air(v)||!eligible(v,h)||
               (vs && (vs->marchHouse||vs->until||vs->kiteuntil||vs->aid||vs->tactical))||
               !live(goal) || I(goal,0x10)!=p->alarm ||
               !defenseShot(v,goal,h,&g)||nativeRange(v,goal,g))continue;
        }
        if(((int(__thiscall*)(void*,int,void*))VT(v,0x278))(v,15,u)!=1)continue;
        for(int i=0;i<3;i++){
            void *t=byid(p->threats[i]);Shot g;
            if(!t||!defenseShot(v,t,h,&g))continue;
            int rank=g.power*8+g.range+4096-dist(v,u);
            if(rank>best){best=rank;pick=v;}
        }
    }
    if(!pick)return 0;
    State *boarding=state(pick,f);
    if(!boarding)return 0;
    boarding->loadNext=f+96;defense_stats[3]++;
    target(pick,0);mission(pick,7);destination(pick,u);s->loadNext=f+96;
    return 1;
}
static int march(void *u,void *h,Plan *p,State *s,int f){
    if(!s->marchHouse){
        if(!p->reliefHouse || !mobilizable(u) || !emergencyPlan(p,h,f))return 0;
        int i=0;
        for(;i<48;i++){
            Dispatch &d=p->orders[i];
            if(d.role==4 && d.until>=f && d.unit==s->id){d.until=0;break;}
        }
        if(i==48)return 0;
        s->marchHouse=p->reliefHouse;s->marchX=p->reliefX;s->marchY=p->reliefY;
        s->marchMission=I(u,0xac);s->marchOld=live(P(u,0x2b4))?I(P(u,0x2b4),0x10):0;
        int length=absn(s->marchX-I(u,0x9c))+absn(s->marchY-I(u,0xa0));
        s->marchEnd=f+clamp(720+length/9,1200,9000);
        s->marchNext=s->marchArrived=s->waveEnemy=0;
        if(s->tactical)yieldNative(s,f);
        strategy_stats[32]++;
    }
    Plan *r=plans+s->marchHouse-1;
    // When the loss window expires, continue only for the same threatened
    // base. A different ally's request must not prolong an obsolete march.
    void *threat=byid(p->rescue);
    int ongoing=threat && distance2(s->marchX,s->marchY,threat)<=radius2(24*256) &&
                r->owner && hostile(r->owner,threat) && hostile(h,threat);
    if(!mobilizable(u)||p->alarm||crisis(p,f)||!r->owner||!inAlliance(h,r->owner)||
       (crisis(r,f)<2 && (r->clearAt || !ongoing))||f>=s->marchEnd){
        s->marchHouse=s->kiteuntil=0;s->aidNext=f+96;
        if(!mobilizable(u)||crisis(p,f))return 0;
        void *old=byid(s->marchOld);Shot g;
        if(old && defenseShot(u,old,h,&g)){
            mission(u,1);target(u,old);destination(u,old);
        }else{
            target(u,0);destination(u,0);mission(u,P(u,0x5d4)?15:s->marchMission==11?11:5);
            if(!P(u,0x5d4) && !p->alarm){
                void *home=approachCell(u,p->homeX,p->homeY);
                if(home){mission(u,2);destination(u,home);}
            }
        }
        return 1;
    }
    if(!s->marchArrived && distance2(s->marchX,s->marchY,u)>radius2(10*256)){
        if(f>=s->marchNext && (!s->marchNext || I(u,0xac)!=2 || !P(u,0x5a4) || P(u,0x2b4))){
            void *cell=approachCell(u,s->marchX,s->marchY);
            s->marchNext=f+24;
            if(cell){target(u,0);mission(u,2);destination(u,cell);}
        }
        return 1;
    }
    if(!s->marchArrived){s->marchArrived=1;strategy_stats[33]++;}
    if(s->kiteuntil && kite(u,h,s,f))return 1;
    Neighbors area(s->marchX,s->marchY,24*256);
    void *goal=0;Shot gun;
    int best=0;
    while(void *v=area.take()){
        Shot g;
        if(!alive(v)||distance2(s->marchX,s->marchY,v)>radius2(24*256)||
           !hostile(r->owner,v)||!defenseShot(u,v,h,&g))continue;
        int score=65536-dist(u,v)+(P(u,0x2b4)==v?1536:0)+clamp(g.power,0,2048);
        if(score>best){best=score;goal=v;gun=g;}
    }
    if(goal){
        if(enterRange(u,goal,s,gun,f) || (gun.shooter!=u && kite(u,h,s,f,goal)))return 1;
        if(P(u,0x2b4)!=goal || I(u,0xac)!=1){
            mission(u,1);target(u,goal);
            destination(u,nativeRange(u,goal,gun)?0:goal);
        }else kite(u,h,s,f);
    }else if(P(u,0x2b4)){target(u,0);destination(u,0);mission(u,5);}
    return 1;
}
