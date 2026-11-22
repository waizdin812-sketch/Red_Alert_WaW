// Standalone Win32 recorder test; no game process or DEBUG.txt access.
#include "Fuck_RE.cpp"
#include <assert.h>

void sample(unsigned frame, int z, const char* mission = "Move") {
    FuckRE_RecordSnapshot("HIND", 0x12345678, 86, "CC", 0, "Country",
        "human", 13952, 22144, z, 0, -1, "", mission, "None", "South", frame);
}
int main() {
    InitializeCriticalSection(&g.lock);
    g_initialized=2; g.filter_count=1; strcpy_s(g.filter[0],"HIND");
    for (unsigned f=155260; f<=155273; ++f) {
        FuckRE_RecordFrame(f);
        sample(f,624+8*(f-155260));
    }
    assert(g.write==1);
    assert(strstr(g.entries[0].text,"frame=155260-155273"));
    assert(strstr(g.entries[0].text,"pos=13952,22144,624->13952,22144,728"));
    for (unsigned f=155274; f<155300; ++f) sample(f,728);
    assert(g.write==1);
    sample(155300,728,"Guard");
    assert(g.write==2);
    assert(strstr(g.entries[1].text,"mission=Guard"));
    movements[0].start_tick=GetTickCount64()-1001;
    sample(155301,736,"Guard");
    assert(g.write==3);
    assert(!strstr(g.entries[2].text,"flags="));
    // Verify capacity before any dump: compression must happen in the ring.
    const LONG before=g.write;
    for (unsigned f=200000; f<210000; ++f)
        FuckRE_RecordSnapshot("HIND",0x23456789,87,"CC",0,"Country",
            "human",100,200,static_cast<int>(f),0,-1,"","Move","None","East",f);
    assert(g.write==before+1);
    const LONG after_movement=g.write;
    for (unsigned f=210000; f<220000; ++f)
        FuckRE_RecordSnapshot("HIND",0x23456789,87,"CC",0,"Country",
            "human",100,200,209999,0,-1,"","Move","None","East",f);
    assert(g.write==after_movement);
    const LONG before_attackers=g.write;
    // A stationary HIND must not suppress newly arriving reverse relationships.
    for(unsigned f=220000;f<220100;++f) {
        FuckRE_RecordRelation("locked_by",0x11110000,90,0x23456789,87,"HIND","E2",f);
        FuckRE_RecordRelation("locked_by",0x22220000,91,0x23456789,87,"HIND","E2",f);
    }
    assert(g.write==before_attackers+2);
    assert(strstr(g.entries[before_attackers%kCapacity].text,"source_type=E2"));
    assert(strstr(g.entries[before_attackers%kCapacity].text,"target_type=HIND"));
    puts("PASS: two independent E2 attackers produce two compressed relationships, not 200 duplicate rows.");
    puts("PASS: 10000 moving + 10000 identical stationary samples consume exactly ONE ring-buffer slot before export.");
    puts(g.entries[0].text);
    puts("PASS: 14 moving samples -> 1 range; stationary duplicates skipped; mission changes and long segments split; no frame-only rows.");
    return 0;
}
