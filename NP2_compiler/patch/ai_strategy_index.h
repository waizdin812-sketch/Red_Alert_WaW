/* One grid per simulation frame. All links refer to indices into the native
 * Techno vector. A removal can compact it during an update, so a slot has to
 * match its saved object ID before it can be used. No pointer ordering. */
enum { INDEX_LIMIT=16384, BUCKETS=32, HASH_SIZE=16384, BIN_SHIFT=12 };
struct Link { int id, next, sameHash; };
static Link links[INDEX_LIMIT];
static int grid[BUCKETS*BUCKETS], bySerial[HASH_SIZE], indexed, indexFrame=-1;
static int gameModeAI() {
    // CnCNet launches network games as LAN. Campaign remains native.
    if (*(int*)0xa8b238!=5 && *(int*)0xa8b238!=3 && *(int*)0xa8b238!=4) return 0;
    return 1;
}
static int houseIndex(void *h) {
    if (!h) return -1;
    int i=I(h,0x30);
    return (U)i<32u ? i : -1;
}
static int computer(void *h) {
    return houseIndex(h)>=0 && !BYTE(h,0x1ec) && !BYTE(h,0x1ed)
        && P(h,0x34) && !BYTE(P(h,0x34),0x1a6) && !BYTE(h,0x1f5);
}
static int techCount() {
    int n=*(int*)0xa8ec88;
    return n>0 && n<=32768 && *(void***)0xa8ec7c ? n : 0;
}
static void *item(int k) { return (*(void***)0xa8ec7c)[k]; }
static int alive(void *v) {
    return v && BYTE(v,0x90) && !BYTE(v,0x81) && I(v,0x6c)>0;
}
static int binOf(int c) { return clamp(c>>BIN_SHIFT,0,BUCKETS-1); }
static int binXY(int x,int y) { return binOf(x)+BUCKETS*binOf(y); }
static void makeIndex(int f) {
    if (indexFrame==f) return;
    indexFrame=f;
    indexed=techCount();
    if (indexed>INDEX_LIMIT) { indexed=0; return; }
    for (int k=0;k<BUCKETS*BUCKETS;k++) grid[k]=-1;
    // Clear heads only. The object records need no memset.
    for (int k=0;k<HASH_SIZE;k++) bySerial[k]=-1;
    for (int i=indexed-1;i>=0;i--) {
        void *v=item(i);
        if (!alive(v)) continue;
        int id=I(v,0x10), hash=id&(HASH_SIZE-1);
        int b=binXY(I(v,0x9c),I(v,0xa0));
        links[i].id=id;
        links[i].next=grid[b];
        links[i].sameHash=bySerial[hash];
        grid[b]=bySerial[hash]=i;
    }
    order_stats[0]++;
}
static void *byid(int id) {
    if (!id) return 0;
    int n=techCount();
    if (indexed>0) {
        for (int k=bySerial[id&(HASH_SIZE-1)];k>=0;k=links[k].sameHash) {
            if (links[k].id!=id) continue;
            void *v=k<n ? item(k) : 0;
            if (v && I(v,0x10)==id) return alive(v) ? v : 0;
            break;
        }
    }
    // Rare removal/addition in the middle of a frame or an oversized map.
    for (int i=0;i<n;i++) {
        void *v=item(i);
        if (v && I(v,0x10)==id) return alive(v) ? v : 0;
    }
    return 0;
}
// For current engine-owned references only. Saved targets are looked up by ID.
static int live(void *v) {
    if (!v) return 0;
    int kind=((int(__thiscall*)(void*))VT(v,0x2c))(v);
    return (kind==1 || kind==2 || kind==6 || kind==15) && alive(v);
}
struct Neighbors {
    int x, y, first, right, last, next, remaining;
    Neighbors(int px,int py,int radius) {
        first=x=binOf(px-radius);
        y=binOf(py-radius);
        right=binOf(px+radius);
        last=binOf(py+radius);
        next=-1;
        remaining=techCount();
        if (!indexed) remaining=0;
    }
    void *take() {
        while (remaining) {
            if (next<0) {
                if (y>last) return 0;
                next=grid[x+BUCKETS*y];
                if (++x>right) { x=first; y++; }
            } else {
                int k=next;
                next=links[k].next;
                if (k>=remaining || k>=techCount()) continue;
                void *v=item(k);
                if (v && I(v,0x10)==links[k].id && alive(v)) return v;
            }
        }
        return 0;
    }
};
