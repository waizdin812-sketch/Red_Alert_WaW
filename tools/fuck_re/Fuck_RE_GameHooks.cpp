// Optional 32-bit game adapter for Fuck_RE.dll.
//
// This file is intentionally separate from the recorder core.  It is built
// only for the audited Yuri's Revenge binary and does not change any register,
// object field, command, or return value in the game.  If an address is not
// present in the audited executable, the adapter must not be loaded.

#include <Utilities/Macro.h>
#include <TechnoClass.h>
#include <HouseClass.h>
#include <Unsorted.h>
#include <EventClass.h>
#include <WWKeyboardClass.h>
#include <cstdint>
#include <cstring>
#include "Fuck_RE.h"

namespace {
unsigned object_address(const void* object) {
    return static_cast<unsigned>(reinterpret_cast<uintptr_t>(object));
}

int techno_index(const TechnoClass* object) {
    return object ? TechnoClass::Array.FindItemIndex(
        const_cast<TechnoClass*>(object)) : -1;
}

int abstract_index(const AbstractClass* object) {
    return object ? AbstractClass::Array.FindItemIndex(
        const_cast<AbstractClass*>(object)) : -1;
}

void utf8(const wchar_t* source, char* destination, size_t capacity) {
    if (!source || !*source) {
        strcpy_s(destination, capacity, "unknown");
        return;
    }
    if (!WideCharToMultiByte(CP_UTF8, 0, source, -1, destination,
        static_cast<int>(capacity), nullptr, nullptr))
        strcpy_s(destination, capacity, "unknown");
}

void house_names(const HouseClass* owner, char* display, size_t display_size,
        char* country, size_t country_size, const char** kind) {
    if (!owner) {
        strcpy_s(display, display_size, "unowned");
        strcpy_s(country, country_size, "unknown");
        *kind = "none";
        return;
    }

    utf8(owner->Type ? owner->Type->UIName : nullptr, country, country_size);
    if (owner->IsHumanPlayer) {
        utf8(owner->UIName, display, display_size);
        if (!strcmp(display, "unknown") && owner->PlainName[0])
            strcpy_s(display, display_size, owner->PlainName);
        *kind = "human";
    } else {
        strcpy_s(display, display_size, country);
        *kind = "AI";
    }
}

const char* mission_name(Mission mission) {
    switch (mission) {
    case Mission::None: return "None";
    case Mission::Sleep: return "Sleep";
    case Mission::Attack: return "Attack";
    case Mission::Move: return "Move";
    case Mission::QMove: return "QMove";
    case Mission::Retreat: return "Retreat";
    case Mission::Guard: return "Guard";
    case Mission::Sticky: return "Sticky";
    case Mission::Enter: return "Enter";
    case Mission::Capture: return "Capture";
    case Mission::Eaten: return "Eaten";
    case Mission::Harvest: return "Harvest";
    case Mission::Area_Guard: return "Area_Guard";
    case Mission::Return: return "Return";
    case Mission::Stop: return "Stop";
    case Mission::Ambush: return "Ambush";
    case Mission::Hunt: return "Hunt";
    case Mission::Unload: return "Unload";
    case Mission::Sabotage: return "Sabotage";
    case Mission::Construction: return "Construction";
    case Mission::Selling: return "Selling";
    case Mission::Repair: return "Repair";
    case Mission::Rescue: return "Rescue";
    case Mission::Missile: return "Missile";
    case Mission::Harmless: return "Harmless";
    case Mission::Open: return "Open";
    case Mission::Patrol: return "Patrol";
    case Mission::ParadropApproach: return "ParadropApproach";
    case Mission::ParadropOverfly: return "ParadropOverfly";
    case Mission::Wait: return "Wait";
    case Mission::AttackMove: return "AttackMove";
    case Mission::SpyplaneApproach: return "SpyplaneApproach";
    case Mission::SpyplaneOverfly: return "SpyplaneOverfly";
    default: return "Unknown";
    }
}

const char* facing_name(unsigned short raw) {
    static const char* names[] = {
        "North", "NorthEast", "East", "SouthEast",
        "South", "SouthWest", "West", "NorthWest"
    };
    return names[((static_cast<unsigned>(raw) + 4096u) >> 13) & 7u];
}

void record_unit(TechnoClass* unit, unsigned frame) {
    if (!unit || !unit->GetTechnoType()) return;
    const char* type_id = unit->GetTechnoType()->get_ID();
    // TechnoTypeClass::Find is backed by the game's parsed expandmd99.mix;
    // this also rejects malformed names when the MIX uses encryption.
    if (!TechnoTypeClass::Find(type_id) || !FuckRE_IsTrackedType(type_id)) return;
    CoordStruct pos = unit->GetCoords();
    auto* target = unit->Target;
    const char* target_type = "";
    if (target && (target->WhatAmI() == AbstractType::Unit
        || target->WhatAmI() == AbstractType::Aircraft
        || target->WhatAmI() == AbstractType::Building
        || target->WhatAmI() == AbstractType::Infantry)) {
        auto* target_techno = static_cast<TechnoClass*>(target);
        if (target_techno->GetTechnoType())
            target_type = target_techno->GetTechnoType()->get_ID();
    }
    const auto* owner = unit->Owner;
    char owner_name[128], owner_country[128];
    const char* owner_kind = "unknown";
    house_names(owner, owner_name, sizeof(owner_name), owner_country,
        sizeof(owner_country), &owner_kind);
    const char* current_mission = mission_name(unit->CurrentMission);
    const char* queued_mission = mission_name(unit->QueuedMission);
    const char* facing = facing_name(unit->PrimaryFacing.Current().Raw);
    const unsigned address = object_address(unit);
    char state[640];
    sprintf_s(state, "%s|%s|%s|%08X|%08X|%d|%s|%s|%s|%s",
        owner_name, owner_country, owner_kind,
        owner ? static_cast<unsigned>(owner->ArrayIndex) : 0xFFFFFFFFu,
        object_address(target), abstract_index(target), target_type,
        current_mission, queued_mission, facing);
    FuckRE_RecordSnapshot(unit->GetTechnoType()->get_ID(),
        address, techno_index(unit),
        owner_name, owner ? owner->ArrayIndex : -1, owner_country, owner_kind,
        pos.X, pos.Y, pos.Z, object_address(target), abstract_index(target),
        target_type, current_mission, queued_mission, facing, frame);

    // Attackers can change while the tracked unit remains completely still.
    // Scan independently of the tracked unit's own snapshot/relationship cache.
    for (auto* other : TechnoClass::Array) {
        if (!other || other == unit || other->Target != unit || !other->GetTechnoType()) continue;
        const auto* other_type = other->GetTechnoType();
        FuckRE_RecordRelation("locked_by", object_address(other), techno_index(other),
            object_address(unit), techno_index(unit),
            type_id, other_type ? other_type->get_ID() : "", frame);
    }
    if (target)
        FuckRE_RecordRelation("locks", object_address(unit), techno_index(unit),
            object_address(target), abstract_index(target), target_type, type_id, frame);
}
}

// Run just after the game's existing MainLoop_AfterRender call. CnCNet
// Spawner already hooks 0x55DDA5, so use the next instruction boundary to
// avoid overlapping hooks.
DEFINE_HOOK(0x55DDAA, FuckRE_MainLoopAfterRender, 0x5)
{
    static bool ctrl_l_was_down = false;
    // Combine the game's keyboard state with Windows' left/right modifier
    // states. Include the just-pressed bit so a short chord between game ticks
    // is still noticed.
    const SHORT ctrl_state = static_cast<SHORT>(
        GetAsyncKeyState(VK_CONTROL) | GetAsyncKeyState(VK_LCONTROL)
        | GetAsyncKeyState(VK_RCONTROL));
    const SHORT l_state = GetAsyncKeyState('L');
    const auto* keyboard = WWKeyboardClass::Instance;
    const bool ctrl_down = (ctrl_state & 0x8001) != 0
        || (keyboard && (keyboard->Down(VK_CONTROL)
            || keyboard->Down(VK_LCONTROL) || keyboard->Down(VK_RCONTROL)));
    const bool l_down = (l_state & 0x8001) != 0
        || (keyboard && keyboard->Down('L'));
    const bool ctrl_l_down = ctrl_down && l_down;
    if (ctrl_l_down && !ctrl_l_was_down)
        FuckRE_DumpHotkey(static_cast<unsigned>(Unsorted::CurrentFrame));
    ctrl_l_was_down = ctrl_l_down;

    const unsigned frame = static_cast<unsigned>(Unsorted::CurrentFrame);
    for (auto* unit : TechnoClass::Array)
        record_unit(unit, frame);
    return 0;
}

// These are the two audited SYNC dump entry points used by the game when it
// detects a frame CRC mismatch.  They are observation-only: the original
// continuation is preserved, while the recorder receives the same offending
// event metadata before the stock SYNC writer runs.
DEFINE_HOOK(0x64DEA0, FuckRE_SyncMismatch_NoMpDebug, 0x0)
{
    FuckRE_ReportMismatch(static_cast<unsigned>(Unsorted::CurrentFrame),
        "SYNC CRC mismatch (NOMPDEBUG)");
    return 0x64DF3D;
}

DEFINE_HOOK(0x6516F0, FuckRE_SyncMismatch_MpDebug, 0x6)
{
    FuckRE_ReportMismatch(static_cast<unsigned>(Unsorted::CurrentFrame),
        "SYNC CRC mismatch (MPDEBUG)");
    return 0x651781;
}

