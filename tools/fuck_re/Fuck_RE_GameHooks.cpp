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
#include <Networking.h>
#include "Fuck_RE.h"

namespace {
unsigned object_id(AbstractClass* object) {
    return object ? static_cast<unsigned>(object->GetArrayIndex()) : 0xFFFFFFFFu;
}

void record_unit(TechnoClass* unit, unsigned frame) {
    if (!unit || !unit->GetTechnoType()) return;
    const char* type_id = unit->GetTechnoType()->get_ID();
    // TechnoTypeClass::Find is backed by the game's parsed expandmd99.mix;
    // this also rejects malformed names when the MIX uses encryption.
    if (!TechnoTypeClass::Find(type_id) || !FuckRE_IsTrackedType(type_id)) return;
    CoordStruct pos = unit->GetCoords();
    const auto* target = unit->Target;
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
    FuckRE_RecordSnapshot(unit->GetTechnoType()->get_ID(),
        object_id(unit), owner ? static_cast<unsigned>(owner->ArrayIndex) : 0xFFFFFFFFu,
        pos.X, pos.Y, pos.Z, object_id(target), "", unit->GetFacing().Value, frame);

    // Record the inverse relation as well.  This is deliberately O(n) over
    // the existing Techno array and runs only for configured object types.
    for (auto* other : *TechnoClass::Array) {
        if (!other || other == unit || other->Target != unit || !other->GetTechnoType()) continue;
        const auto* other_type = other->GetTechnoType();
        FuckRE_RecordRelation("locked_by", object_id(other), object_id(unit),
            other_type ? other_type->get_ID() : "");
    }
    if (target)
        FuckRE_RecordRelation("locks", object_id(unit), object_id(target), target_type);
}
}

// MainLoop_AfterRender is an observation point already used by the audited
// Spawner build.  Returning zero preserves the original continuation used by
// that hook.  The adapter never calls game methods that mutate state.
DEFINE_HOOK(0x55DDA0, FuckRE_MainLoopAfterRender, 0x5)
{
    const unsigned frame = static_cast<unsigned>(Unsorted::CurrentFrame);
    FuckRE_RecordFrame(frame);
    for (auto* unit : *TechnoClass::Array)
        record_unit(unit, frame);
    return 0;
}

// These are the two audited SYNC dump entry points used by the game when it
// detects a frame CRC mismatch.  They are observation-only: the original
// continuation is preserved, while the recorder receives the same offending
// event metadata before the stock SYNC writer runs.
DEFINE_HOOK(0x64DEA0, FuckRE_SyncMismatch_NoMpDebug, 0x0)
{
    GET(NetworkEvent*, event, ECX);
    FuckRE_ReportMismatch(static_cast<unsigned>(Unsorted::CurrentFrame),
        event ? "SYNC CRC mismatch (NOMPDEBUG)" : "SYNC mismatch (no event)");
    return 0x64DF3D;
}

DEFINE_HOOK(0x6516F0, FuckRE_SyncMismatch_MpDebug, 0x6)
{
    GET(NetworkEvent*, event, EDX);
    FuckRE_ReportMismatch(static_cast<unsigned>(Unsorted::CurrentFrame),
        event ? "SYNC CRC mismatch (MPDEBUG)" : "SYNC mismatch (no event)");
    return 0x651781;
}

