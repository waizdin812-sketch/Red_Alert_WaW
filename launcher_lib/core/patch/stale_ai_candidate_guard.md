# stale_ai_candidate_guard

## Purpose

This optional patch protects the NPSE #359 AI weapon-value lookup helpers used
while an AI is defeated, surrendering, or selling its base, and the naval AI
candidate-evaluation crashes at `0x00C29BFD` and `0x00C29C09`. Historical reports
showed instruction fetches at `0xB9`/`0x09`; in the current #359 image the
corresponding extension helpers are in `.lyd` at `0xC29BD8`, `0xC29BF8`,
`0xC29C18`, and `0xC29C38`.

## Root cause and scope

The helpers use slots 0..10 inline and larger slots through an object-relative
array at `+0x1FC`. During AI teardown an object or that array can be absent.
Corrupt negative indices also pass the original signed `jg` branch as inline
indices and read before the table. The patch returns a zero floating-point
modifier for invalid bases, negative indices, and missing or obviously stale
extension arrays, while preserving valid slot and extension-index semantics.
It does not alter house ownership, target selection, or normal sale behavior.

The four hooks are signature-checked for the NPSE #359 image and are applied
through `patch_list` as `stale_ai_candidate_guard`. Existing
`ai_sell_ie_guard` configuration entries migrate to the new ID. Removing the
name restores the original bytes. The patch is deliberately limited to #359's `.lyd` helpers;
older NP2-only addresses are historical evidence and are not modified.

## Validation

`tests/test_stale_ai_candidate_guard.py` covers installation/removal, patch-list
registration, invalid base/array/index guards, and valid inline/extension
lookups. For the runtime launch check, the game used
`output/nordic-normal-ingame-20261121/game/ddraw.ini` in windowed GDI mode at
1280×900. The patched process loaded all four Hook stubs and completed map
initialization. For the naval runtime run, `spawn.ini` was temporarily configured with
`PlayerCount=2` and `AIPlayers=1`, and the test map assigned its preplaced fleet
and base to the AI house. The game initialized that fleet, created Allied AI
teams (including factory attack and engineer-rush teams), remained responsive
for more than a minute, and produced no new IE. All four hooks still pointed to
the guard stubs in the live process. The temporary map, spawn configuration,
and deployment executable were restored, with SHA-256 hashes matching their
pre-test copies. This exercises the naval AI runtime path, though it does not
reproduce the original teardown crash deliberately.
