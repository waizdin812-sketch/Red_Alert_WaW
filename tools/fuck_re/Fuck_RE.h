#pragma once

#ifdef _WIN32
#define FUCK_RE_EXPORT extern "C" __declspec(dllexport)
#else
#define FUCK_RE_EXPORT extern "C"
#endif

// These entry points are deliberately observation-only.  A verified game
// hook can call them after extracting a snapshot; they never return a value
// used by the game and therefore cannot alter simulation decisions.
FUCK_RE_EXPORT void __cdecl FuckRE_RecordSnapshot(const char* type,
                                                  unsigned object_id,
                                                  unsigned owner,
                                                  int x, int y, int z,
                                                  unsigned target_id,
                                                  const char* mission,
                                                  int facing,
                                                  unsigned flags);
FUCK_RE_EXPORT void __cdecl FuckRE_RecordRelation(const char* relation,
                                                  unsigned source_id,
                                                  unsigned target_id,
                                                  const char* target_type);
FUCK_RE_EXPORT void __cdecl FuckRE_ReportMismatch(unsigned frame,
                                                  const char* reason);
FUCK_RE_EXPORT void __cdecl FuckRE_DumpHotkey(unsigned frame);
// Called by the optional game-side adapter once per simulation frame.  The
// adapter performs only read-only object inspection and submits rows through
// the same bounded recorder used by the public snapshot API.
FUCK_RE_EXPORT void __cdecl FuckRE_RecordFrame(unsigned frame);
FUCK_RE_EXPORT int __cdecl FuckRE_IsTrackedType(const char* type);
