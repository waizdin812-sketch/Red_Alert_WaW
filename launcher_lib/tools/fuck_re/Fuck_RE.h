#pragma once

#ifdef _WIN32
#define FUCK_RE_EXPORT extern "C" __declspec(dllexport)
#else
#define FUCK_RE_EXPORT extern "C"
#endif

// Legacy ABI exports below remain for existing callers. Schema 2 acquires
// whole frames through FuckRE_RecordFrame; text snapshot/relation calls are
// compatibility no-ops. There is no object allow-list in schema 2.
FUCK_RE_EXPORT void __cdecl FuckRE_RecordSnapshot(const char* type,
                                                  unsigned object_address,
                                                  int object_index,
                                                  const char* owner_name,
                                                  int owner_index,
                                                  const char* owner_country,
                                                  const char* owner_kind,
                                                  int x, int y, int z,
                                                  unsigned target_address,
                                                  int target_index,
                                                  const char* target_type,
                                                  const char* mission,
                                                  const char* queued_mission,
                                                  const char* facing,
                                                  unsigned frame);
FUCK_RE_EXPORT int __cdecl FuckRE_ShouldRecordSnapshot(
                                                  unsigned object_address,
                                                  const char* snapshot);
FUCK_RE_EXPORT void __cdecl FuckRE_RecordRelation(const char* relation,
                                                  unsigned source_address,
                                                  int source_index,
                                                  unsigned target_address,
                                                  int target_index,
                                                  const char* target_type,
                                                  const char* source_type = "",
                                                  unsigned frame = 0);
FUCK_RE_EXPORT void __cdecl FuckRE_ReportMismatch(unsigned frame,
                                                  const char* reason);
FUCK_RE_EXPORT void __cdecl FuckRE_DumpHotkey(unsigned frame);
// Called by the optional game-side adapter once per simulation frame.  The
// adapter performs only read-only object inspection and submits rows through
// the same bounded recorder used by the public snapshot API.
FUCK_RE_EXPORT void __cdecl FuckRE_RecordFrame(unsigned frame);
FUCK_RE_EXPORT int __cdecl FuckRE_IsTrackedType(const char* type);
