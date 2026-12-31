// Keep the real shooter for slot, range and reload queries. The engine
// positions limbo passengers through their transporter during range checks.
static int nativeRange(void *u,void *v,Shot &a){
    if(a.shooter==u)
        return ((B(__thiscall*)(void*,void*,int))VT(u,0x3a8))(u,v,a.slot)!=0;
    int dx=(I(u,0x9c)-I(v,0x9c))/16,dy=(I(u,0xa0)-I(v,0xa0))/16;
    int r=a.range/16,m=a.minrange/16;
    return dx*dx+dy*dy<=r*r && dx*dx+dy*dy>=m*m;
}
static int shot(void *u,void *v,Shot *out){
    if(!I(u,0x114) || !openCarrier(u))return singleShot(u,v,out);
    // Evaluate each distinct effective firing band. Avoid pulling nine
    // short-range guns out of combat for one weak long-range weapon.
    Shot guns[65];
    int n=0,limit=clamp(I(u,0x114),0,64);
    if(singleShot(u,v,guns) && legalFire(fireError(u,v,guns)))++n;
    int hull=n;
    void *p=P(u,0x118);
    for(int i=0;p && i<limit;i++,p=P(p,0x30)){
        if(P(p,0x11c)!=u)break;
        if(!BYTE(p,0x90)||I(p,0x6c)<=0||specialMission(p))continue;
        if(singleShot(p,v,guns+n) && legalFire(fireError(p,v,guns+n)))++n;
    }
    int best=0;
    for(int i=0;i<n;i++){
        int r=guns[i].range,total=0;
        for(int j=0;j<n;j++)
            if(guns[j].range>=r && guns[j].minrange<=r)
                total+=clamp(guns[j].power,1,20000);
        int score=total*(256+clamp(r/4,0,1024));
        if(score>best){best=score;*out=guns[i];out->power=total;}
    }
    if(n>hull){
        defense_stats[5]++; // viable passenger band evaluations
        defense_stats[6]=out->range;
        defense_stats[7]=out->power;
    }
    return best!=0;
}

static int armedThreat(void *v){
    int count=I(v,0x114)>0 && openCarrier(v)?clamp(I(v,0x114),0,64):0;
    void *p=v;
    for(int i=0;p && i<=count;i++){
        if(i && P(p,0x11c)!=v)break;
        if(BYTE(p,0x90) && I(p,0x6c)>0){
            for(int w=0;w<2;w++){
                void *slot=((void*(__thiscall*)(void*,int))VT(p,0x3f8))(p,w);
                if(slot && P(slot,0) && I(P(slot,0),0xa4)>0)return 1;
            }
        }
        p=P(p,i?0x30:0x118);
    }
    return 0;
}
