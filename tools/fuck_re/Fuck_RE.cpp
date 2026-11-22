#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <vector>
#include <string>

#include "Fuck_RE.h"

namespace {
// The adapter emits one snapshot plus relation rows per tracked object.  A
// change-only snapshots make this bounded ring substantially more useful than
// per-frame duplicate logging while retaining a fixed memory ceiling.
constexpr unsigned kCapacity = 65536;
constexpr unsigned kText = 768;
constexpr unsigned kTrackedObjects = 4096;
constexpr ULONGLONG kWindowMs = 10'000;
struct Entry { unsigned long long tick; char text[kText]; };
struct SnapshotState { unsigned address; char text[kText]; };
struct MovementState {
    unsigned address, slot, first_frame, last_frame;
    LONG sequence;
    ULONGLONG start_tick, last_tick;
    int first_x, first_y, first_z, x, y, z;
    char metadata[kText];
};
MovementState movements[kTrackedObjects];
unsigned movement_count;
struct State {
    volatile LONG write;
    volatile LONG enabled;
    CRITICAL_SECTION lock;
    Entry entries[kCapacity];
    SnapshotState snapshots[kTrackedObjects];
    unsigned snapshot_count;
    char filter[64][32];
    unsigned filter_count;
    char root[MAX_PATH];
    char config[MAX_PATH];
};
State g;
char known[512][32]; unsigned known_count;
volatile LONG g_initialized = 0;

void initialize_once();

bool is_comment_or_empty(const char* p) {
    while (*p == ' ' || *p == '\t') ++p;
    return *p == 0 || *p == '#' || *p == ';';
}
bool valid_type(const char* p) {
    if (!p || !*p) return false;
    for (unsigned i=0; i<g.filter_count; ++i)
        if (_stricmp(g.filter[i], p) == 0) return true;
    return false;
}
void trim(char* p) {
    char* begin = p;
    while (*begin == ' ' || *begin == '\t') ++begin;
    char* e = p + strlen(p);
    while (e > p && (e[-1] == ' ' || e[-1] == '\t' || e[-1] == '\r' || e[-1] == '\n')) --e;
    *e = 0;
    if (begin != p) memmove(p, begin, strlen(begin) + 1);
}
bool known_type(const char* value) {
    for (unsigned i=0; i<known_count; ++i)
        if (_stricmp(known[i], value) == 0) return true;
    return false;
}
unsigned mix_hash(const char* name) {
    unsigned crc = 0;
    for (const unsigned char* p = reinterpret_cast<const unsigned char*>(name); *p; ++p) {
        unsigned char c = *p;
        if (c >= 'A' && c <= 'Z') c = static_cast<unsigned char>(c + ('a' - 'A'));
        crc ^= c;
        for (int i = 0; i < 8; ++i)
            crc = (crc & 1) ? ((crc >> 1) ^ 0xEDB88320u) : (crc >> 1);
    }
    return crc;
}
void load_rules() {
    char path[MAX_PATH];
    strcpy_s(path, g.root); strcat_s(path, "expandmd99.mix");
    FILE* mix = fopen(path, "rb");
    if (!mix) return;
    fseek(mix, 0, SEEK_END); long length = ftell(mix); rewind(mix);
    if (length < 10 || length > 128 * 1024 * 1024) { fclose(mix); return; }
    std::vector<unsigned char> data(static_cast<size_t>(length));
    if (fread(data.data(), 1, data.size(), mix) != data.size()) { fclose(mix); return; }
    fclose(mix);
    const unsigned char* p = data.data();
    size_t index = 0, body = 0; unsigned count = 0;
    unsigned short first = p[0] | (p[1] << 8);
    unsigned short flags = (first == 0 && length >= 4) ? (p[2] | (p[3] << 8)) : 0;
    if (first == 0 && (flags & 2)) return; // encrypted MIX requires the game's key
    if (first == 0) { count = p[4] | (p[5] << 8); index = 10; body = index + count * 12; }
    else { count = first; index = 6; body = index + count * 12; }
    if (body > data.size() || count > 100000) return;
    unsigned rules_hash = mix_hash("rulesmd.ini");
    unsigned rules_off = 0, rules_size = 0;
    for (unsigned i = 0; i < count; ++i) {
        size_t at = index + i * 12;
        unsigned h = p[at] | (p[at+1]<<8) | (p[at+2]<<16) | (p[at+3]<<24);
        if (h == rules_hash) {
            unsigned off = p[at+4] | (p[at+5]<<8) | (p[at+6]<<16) | (p[at+7]<<24);
            rules_off = static_cast<unsigned>(body + off);
            rules_size = p[at+8] | (p[at+9]<<8) | (p[at+10]<<16) | (p[at+11]<<24);
            break;
        }
    }
    if (!rules_size || static_cast<size_t>(rules_off) + rules_size > data.size()) return;
    std::string rules(reinterpret_cast<const char*>(p + rules_off), rules_size);
    const char* cursor = rules.c_str();
    char line[256];
    size_t pos = 0;
    while (pos < rules.size() && known_count < 512) {
        size_t end = rules.find('\n', pos);
        if (end == std::string::npos) end = rules.size();
        size_t n = (end - pos < sizeof(line)-1) ? end - pos : sizeof(line)-1;
        memcpy(line, cursor + pos, n); line[n] = 0;
        trim(line);
        if (line[0] == '[') {
            char* close = strchr(line + 1, ']');
            if (close) { *close = 0; if (strlen(line + 1) < sizeof(known[0])) strcpy_s(known[known_count++], line + 1); }
        }
        pos = end + 1;
    }
    /* Do not fall back to a loose rules file: the game source of truth is MIX. */
}
void load_filter() {
    FILE* f = fopen(g.config, "rb");
    if (!f) return;
    char line[256];
    while (g.filter_count < 64 && fgets(line, sizeof(line), f)) {
        trim(line);
        if (is_comment_or_empty(line)) continue;
        // The DLL only accepts IDs that were exported from RulesMD.ini by
        // the launcher validator.  The validator writes the marker file next
        // to this list; unrecognised names are ignored by design.
        if (strlen(line) >= sizeof(g.filter[0])) continue;
        for (char* p=line; *p; ++p) if (*p >= 'a' && *p <= 'z') *p -= ('a'-'A');
        bool duplicate=false;
        for (unsigned i=0; i<g.filter_count; ++i) duplicate |= !_stricmp(g.filter[i], line);
        // When expandmd99.mix is encrypted, the game itself is the only
        // authoritative parser.  Keep the candidate here and let the YRpp
        // adapter validate it with TechnoTypeClass::Find after MIX loading.
        if (!duplicate && (known_count == 0 || known_type(line)))
            strcpy_s(g.filter[g.filter_count++], line);
    }
    fclose(f);
}
void append_text(const char* text) {
    EnterCriticalSection(&g.lock);
    LONG n = InterlockedIncrement(&g.write) - 1;
    Entry& e = g.entries[(unsigned)n % kCapacity];
    e.tick = GetTickCount64();
    strncpy_s(e.text, text, _TRUNCATE);
    LeaveCriticalSection(&g.lock);
}
void append_debug(const char* text) {
    char path[MAX_PATH];
    strcpy_s(path, g.root);
    strcat_s(path, "\\DEBUG.txt");
    FILE* f = fopen(path, "ab");
    if (!f) return;
    fprintf(f, "\r\n[Fuck_RE] %s\r\n", text);
    fclose(f);
}

void initialize_once() {
    LONG state = InterlockedCompareExchange(&g_initialized, 1, 0);
    if (state == 2) return;
    if (state == 1) {
        while (g_initialized == 1) Sleep(0);
        return;
    }
    load_rules();
    load_filter();
    InterlockedExchange(&g.enabled, g.filter_count ? 1 : 0);
    InterlockedExchange(&g_initialized, 2);
}
}

FUCK_RE_EXPORT void __cdecl FuckRE_RecordSnapshot(const char* type,
        unsigned object_address, int object_index, const char* owner_name,
        int owner_index, const char* owner_country, const char* owner_kind,
        int x, int y, int z, unsigned target_address, int target_index,
        const char* target_type, const char* mission, const char* queued_mission,
        const char* facing, unsigned frame) {
    initialize_once();
    if (!type || !valid_type(type)) return;
    char row[kText], target[16];
    if (target_address) sprintf_s(target, "0x%08X", target_address);
    else strcpy_s(target, "none");
    sprintf_s(row, "snapshot type=%s object=0x%08X object_index=%d owner=%s owner_index=%d owner_country=%s owner_kind=%s target=%s target_index=%d target_type=%s mission=%s queued_mission=%s facing=%s",
              type, object_address, object_index,
              owner_name ? owner_name : "unknown", owner_index,
              owner_country ? owner_country : "unknown",
              owner_kind ? owner_kind : "unknown",
              target, target_index,
              target_type ? target_type : "", mission ? mission : "unknown",
              queued_mission ? queued_mission : "unknown",
              facing ? facing : "unknown");
    EnterCriticalSection(&g.lock);
    const ULONGLONG now = GetTickCount64();
    MovementState* item = nullptr;
    for (unsigned i=0; i<movement_count; ++i)
        if (movements[i].address==object_address) { item=&movements[i]; break; }
    const bool fresh = !item;
    if (fresh) {
        if (movement_count<kTrackedObjects) item=&movements[movement_count++];
        else {
            item=&movements[0];
            for (unsigned i=1; i<kTrackedObjects; ++i)
                if (movements[i].last_tick<item->last_tick) item=&movements[i];
        }
        ZeroMemory(item, sizeof(*item));
        item->address=object_address;
    }
    const bool same = !fresh && !strcmp(item->metadata,row);
    const bool moved = x!=item->x || y!=item->y || z!=item->z;
    if (same && !moved) { LeaveCriticalSection(&g.lock); return; }
    // Bound movement segments to one second, preserving a bounded recent window.
    const bool merge = same && frame>=item->last_frame
        && now-item->last_tick<=250 && now-item->start_tick<=1000
        && item->sequence>=g.write-static_cast<LONG>(kCapacity);
    if (!merge) {
        item->sequence=InterlockedIncrement(&g.write)-1;
        item->slot=static_cast<unsigned>(item->sequence)%kCapacity;
        item->start_tick=now; item->first_frame=frame;
        item->first_x=x; item->first_y=y; item->first_z=z;
        strcpy_s(item->metadata,row);
    }
    item->last_tick=now; item->last_frame=frame;
    item->x=x; item->y=y; item->z=z;
    Entry& entry=g.entries[item->slot]; entry.tick=now;
    if (merge)
        sprintf_s(entry.text, "%s frame=%u-%u pos=%d,%d,%d->%d,%d,%d",
            row,item->first_frame,frame,item->first_x,item->first_y,item->first_z,x,y,z);
    else
        sprintf_s(entry.text, "%s frame=%u pos=%d,%d,%d",row,frame,x,y,z);
    LeaveCriticalSection(&g.lock);
}

FUCK_RE_EXPORT int __cdecl FuckRE_ShouldRecordSnapshot(unsigned address,
        const char* snapshot) {
    initialize_once();
    if (!address || !snapshot) return 1;
    EnterCriticalSection(&g.lock);
    SnapshotState* free_slot = nullptr;
    for (unsigned i = 0; i < g.snapshot_count; ++i) {
        SnapshotState* item = &g.snapshots[i];
        if (item->address != address) continue;
        if (strcmp(item->text, snapshot) == 0) {
            LeaveCriticalSection(&g.lock);
            return 0;
        }
        strcpy_s(item->text, snapshot);
        LeaveCriticalSection(&g.lock);
        return 1;
    }
    if (g.snapshot_count < kTrackedObjects)
        free_slot = &g.snapshots[g.snapshot_count++];
    if (free_slot) {
        free_slot->address = address;
        strcpy_s(free_slot->text, snapshot);
    }
    LeaveCriticalSection(&g.lock);
    return 1;
}

FUCK_RE_EXPORT void __cdecl FuckRE_RecordRelation(const char* relation,
        unsigned source_address, int source_index, unsigned target_address,
        int target_index, const char* target_type, const char* source_type, unsigned frame) {
    initialize_once();
    char row[kText];
    sprintf_s(row, "relation=%s source=0x%08X source_index=%d source_type=%s target=0x%08X target_index=%d target_type=%s",
              relation ? relation : "", source_address, source_index,
              source_type ? source_type : "",
              target_address, target_index, target_type ? target_type : "");
    struct RelationRange {
        unsigned source, target, slot, first_frame; LONG sequence;
        ULONGLONG start, last; char metadata[kText];
    };
    static RelationRange ranges[kTrackedObjects];
    static unsigned count=0;
    EnterCriticalSection(&g.lock);
    const ULONGLONG now=GetTickCount64();
    RelationRange* item=nullptr;
    for (unsigned i=0;i<count;++i)
        if (ranges[i].source==source_address && ranges[i].target==target_address
            && !strcmp(ranges[i].metadata,row)) { item=&ranges[i]; break; }
    const bool merge=item && now-item->last<=250 && now-item->start<=1000
        && item->sequence>=g.write-static_cast<LONG>(kCapacity);
    if (!item) {
        if(count<kTrackedObjects) item=&ranges[count++];
        else {
            item=&ranges[0];
            for(unsigned i=1;i<count;++i) if(ranges[i].last<item->last) item=&ranges[i];
        }
    }
    if(!merge) {
        item->source=source_address; item->target=target_address;
        item->sequence=InterlockedIncrement(&g.write)-1;
        item->slot=static_cast<unsigned>(item->sequence)%kCapacity;
        item->first_frame=frame; item->start=now; strcpy_s(item->metadata,row);
    }
    item->last=now;
    Entry& entry=g.entries[item->slot]; entry.tick=now;
    sprintf_s(entry.text,"%s frame=%u-%u",row,item->first_frame,frame);
    LeaveCriticalSection(&g.lock);
}

FUCK_RE_EXPORT void __cdecl FuckRE_ReportMismatch(unsigned frame, const char* reason) {
    initialize_once();
    char path[MAX_PATH];
    EnterCriticalSection(&g.lock);
    // Dump only the retained window.  The game continues if the file cannot
    // be opened; diagnostics are never allowed to become a game dependency.
    strcpy_s(path, g.root); strcat_s(path, "\\DEBUG.txt");
    FILE* f = fopen(path, "ab");
    if (f) {
        fprintf(f, "\r\n[Fuck_RE] MISMATCH frame=%u reason=%s\r\n", frame, reason ? reason : "");
        LONG end = g.write, begin = end > (LONG)kCapacity ? end - kCapacity : 0;
        const ULONGLONG now = GetTickCount64();
        const ULONGLONG cutoff = now > kWindowMs ? now - kWindowMs : 0;
        for (LONG i=begin; i<end; ++i) {
            const Entry& entry = g.entries[(unsigned)i % kCapacity];
            if (entry.tick < cutoff) continue;
            fprintf(f, "[Fuck_RE] tick=%llu %s\r\n", entry.tick, entry.text);
        }
        fclose(f);
    }
    LeaveCriticalSection(&g.lock);
}

FUCK_RE_EXPORT void __cdecl FuckRE_DumpHotkey(unsigned frame) {
    initialize_once();
    char path[MAX_PATH];
    strcpy_s(path, g.root); strcat_s(path, "\\DEBUG.txt");
    EnterCriticalSection(&g.lock);
    FILE* f = fopen(path, "ab");
    if (f) {
        const ULONGLONG now = GetTickCount64();
        const ULONGLONG cutoff = now > kWindowMs ? now - kWindowMs : 0;
        LONG end = g.write, begin = end > (LONG)kCapacity ? end - (LONG)kCapacity : 0;
        unsigned recent_snapshots = 0;
        for (LONG i=begin; i<end; ++i) {
            const Entry& entry = g.entries[(unsigned)i % kCapacity];
            if (entry.tick >= cutoff && strstr(entry.text, "snapshot type="))
                ++recent_snapshots;
        }
        fprintf(f, "\r\n[Fuck_RE] MANUAL DUMP (Ctrl+L) frame=%u\r\n",
            frame);
        if (!g.filter_count) {
            fprintf(f, "[Fuck_RE] No valid type IDs found in .temp\\RE_Object.txt; the list is empty, missing, or invalid.\r\n");
        } else {
            fprintf(f, "[Fuck_RE] Configured IDs: %u; snapshots in last 10 seconds: %u\r\n",
                g.filter_count, recent_snapshots);
            if (!recent_snapshots)
                fprintf(f, "[Fuck_RE] No matching units were recorded. Build/spawn a configured unit and try again.\r\n");
        }
        bool wrote = false;
        for (LONG i=begin; i<end; ++i) {
            const Entry& entry = g.entries[(unsigned)i % kCapacity];
            if (entry.tick < cutoff) continue;
            fprintf(f, "[Fuck_RE] tick=%llu %s\r\n", entry.tick, entry.text);
            wrote = true;
        }
        if (!wrote)
            fprintf(f, "[Fuck_RE] No records remain in the last 10 seconds.\r\n");
        fclose(f);
    }
    LeaveCriticalSection(&g.lock);
}

FUCK_RE_EXPORT void __cdecl FuckRE_RecordFrame(unsigned) {
    // Compatibility export: meaningful snapshot rows already contain frame numbers.
}

FUCK_RE_EXPORT int __cdecl FuckRE_IsTrackedType(const char* type) {
    initialize_once();
    return (type && valid_type(type)) ? 1 : 0;
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(h);
        ZeroMemory(&g, sizeof(g));
        InitializeCriticalSection(&g.lock);
        GetModuleFileNameA(NULL, g.root, MAX_PATH);
        char* slash = strrchr(g.root, '\\');
        if (slash) slash[1] = 0;
        strcpy_s(g.config, g.root); strcat_s(g.config, ".temp\\RE_Object.txt");
        // Do not touch the filesystem from DllMain.  Syringe may hold the
        // loader lock while loading this module; deferred initialization keeps
        // a missing/malformed diagnostic file harmless to the game.
    }
    return TRUE;
}
