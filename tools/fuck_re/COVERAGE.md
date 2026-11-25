# Fuck_RE acceptance audit — 2026-11-25

Goal remains open. A successful synthetic smoke test does not prove parity with SYNC.

Pinned EXE SHA256: 6106557fab93c9be51e8d160a76d09be0befaa2c929e23ef94f81232b062fdc5.
Independent reference: docs/RE/1124/1/SYNC0.TXT.

## Native report evidence

| Content | Native evidence | Current implementation / remaining work |
|---|---|---|
| Object category CRC sections | 0x64F2D3–0x650Axx | 43 categories, including Bullet Type's at 0x650464. All membership arrays captured; native per-object CalculateChecksum results still missing. |
| Native object checksum | 0x64F302 calls vtable+0x34 with Checksummer | Must audit pure calculation or reproduce it; raw memory hash is not equivalent. |
| CRC history | 0x64E1DB–0x64E1FC reads 256 words at 0xB04474 | Candidate archives all 256 words in every frame and prints CRC[i] lines. |
| Player details | 0x64E21B–0x64E2A8 | House bytes captured, but player display/country UI strings and color pointed-to records not fully captured/rendered. |
| Infantry / Unit / Building / Aircraft details | 0x64E307–0x64EC70 | Raw instance plus mission/position/health/target readable. NativeFacing.h and Python decoder now reproduce current body/turret facing from archived timers, verified against actual 0x4C93D0 for 1003 inputs. Navigation target coordinates and vehicle locomotor track/index/speed still need parity verification. |
| Vehicle locomotor properties | 0x64E717–0x64E7D1 reads object+0x674, invokes slots 0xBC/0xC0/0xC4 | NativeLocomotor.h now reads audited Drive/Ship fields at interface+0x54/+0x58/+0x48 and default -1 getters. Verifies runtime getter machine bytes before reading; unknown/patched methods explicitly unavailable and increment issues. All actual in-game locomotor coverage still requires verification. |
| Map and Logic layers | 0x64ECAC–0x64F1DB | Ordered membership captured; native coordinate contribution/aggregate CRC not yet reproduced. |
| Random Number | 0x64F1EE calls 0x65C780 on Scenario+0x218 | NativeRng.h and decoder now preview from archived bytes; direct-readable RandomNumber output. Python differential test executes actual EXE 0x65C780 in Unicorn for 103 states including wrap, same-index and disabled cases. C++ test verifies matching result and no input mutation. |
| Offending event | 0x64F250–0x64F2A9 / 0x651FDC–0x652046 | Candidate now copies packed 14 bytes at trigger time from NoMPDEBUG ECX / MPDEBUG EDX. SyncEvent.h prints Type+0, signed ID+2, Frame+3, CRC+7, CommandCount+0xB, Delay+0xD; decoder retains metadata. Invalid pointers produce unreadable, manual exports not_applicable. |
| Version/CPU/FPS/latency/network metadata | 0x64DF52–0x64E1BC | FPS numerator/divisor, max-ahead, latency, game speed and frame-send rate now captured/readable. Version/CPU and network peer records remain. |

The report mutates 0xAC51FC and advances RNG. Invoking it every frame is not acceptable.

## Retention

Candidate ring now retains at least 30 sampled frames after warmup under byte-budget
pressure; 64 MiB is a soft target. It rebases dependent frames before eviction and
never clears history solely because an individual frame exceeds that target.
Portable pressure regression runs 100 changing frames, verifies a 30-frame floor,
consecutive frame numbers and exact decoding. This does not prove live sampling
has no gaps or issues, nor does it resolve memory exhaustion / per-frame data caps.
Dump reports actual consecutive and complete_consecutive depth explicitly.
Overall minimum-30 complete live frames acceptance remains open.

## Readability and legacy behavior

ReadableHistory.h renders archived frames only at dump time; no live-memory access.
HIND regression verifies type resolution, mission names, position and target changes,
and reverse locked_by observations. Missing observations are labeled
no_longer_observed (not assumed destroyed); first observations are not assumed spawn.
Legacy snapshot/relation exports remain no-ops; equivalent observation is derived
from full frames, but readable owner UI names, exact facing and 10-second compressed
behavior history are not yet restored. Player command causality was never established
by the old snapshots and must not be claimed.

New category appended at group ID 54 to preserve old schema-2 group meanings.
Readable records are interleaved with machine records; decoder ignores readable lines.

## Next implementation gates

1. Extend frame format with report globals, external references and trigger metadata.
2. Audit native checksum routines and add per-frame equivalent values without changing simulation state.
3. Guarantee >=30 retained frames after warmup; stress capacity and loss signaling.
4. Finish readable native fields and all-unit behavior summaries; test address reuse and unresolved objects.
5. Compare recorder/native output on the same live frame and validate state/RNG invariance and frame cost.
6. Build and deploy only the verified final DLL; leave goal active until these gates pass.

## Work continuation

Candidate output is .temp/fuck-re-build/Fuck_RE.dll; root DLL has NOT been
updated in this goal turn. Build uses /tmp/waw-fuckre-toolchain/
llvm-mingw-20240619-msvcrt-ubuntu-20.04-x86_64/bin/i686-w64-mingw32-clang++.
Wine harness is .temp/fuck-re-build/test_windows_history.exe, prefix
/tmp/waw-fuckre-prefix-fast, executable /tmp/waw-fuckre-wine/
wine-10.0-amd64-wow64/bin/wine. Run in the build directory so its DeleteFileA
does not affect the root historical DEBUG.txt.

Frame extensions follow the original groups: magic 0x33585445, count=1,
payload length=1048, six global words followed by 256 CRC words.
Old schema-2 frames without the extension remain decodable.
Readable HIND test is a portable synthetic frame; Win32 harness currently has
an Infantry object without a type pointer, so type=unavailable there is expected.

Verified native type accessors (vtable+0x88) are simple loads: Unit/Aircraft
instance+0x6C4, Infantry+0x6C0, Building+0x520. House ArrayIndex+0x30,
Type+0x34. Exact building GetCoords differs from base position and needs audit.
RNG 0x65C780 reads disabled byte+0; otherwise XORs table[index1] and table[index2],
stores at index1 and increments both indices modulo 250. The next result can
be derived from archived 1012 bytes without modifying the live scenario.
NoMPDEBUG event argument arrives in ECX (saved at 0x64DEB2);
MPDEBUG ECX is a player index and EDX is another argument: audit before reading.

Native CRC audit started: Abstract 0x410410 adds UniqueID+0x10 and byte+0x20.
Aircraft 0x41B610 calls Foot 0x4DBAD0, then fields 0x6C9/0x6D0/0x6D1/0x6D3.
Object 0x5F6250 has an NPSE jump at 0x5F6259 to 0xC4C3F3; do not audit only
the original straight-line body. Factory 0x4CA430 calls debug logger 0x4068E0
repeatedly and dereferences production object+0x58 before null checks, so blindly
calling all native checksummers per frame can cause log I/O and null faults.
SafeChecksummer in Ares/YRpp/Checksummer.h documents the original 12-byte
accumulator's out-of-bounds padding write; allocate guarded padding if invoking
audited native helper code in a test. Native report reuses the accumulator across
objects; verify cumulative seed/reset semantics rather than assuming each CRC
starts from zero.

Latest built candidate SHA256 f649703e9602d4badd549d4a39e57ec15082d83cfce664aef3c34eee6c62bf47.
Portable ring pressure test, readable HIND test and four Python tests passed.
Wine session 48175 completed with exit 0 on the next continuation: load,
100-frame capture, normal no-disk-I/O, mismatch dump/dedup and unload passed
for candidate f649703e9602d4badd549d4a39e57ec15082d83cfce664aef3c34eee6c62bf47
(retention + global extension). Root historical DEBUG.txt is untouched.
Subsequent NativeRng.h/readable RNG changes passed 5 Python tests including
actual-machine-code differential testing, plus portable C++ RNG/readability tests.
Build session 78221 completed successfully without deployment.

Next continuation adds offending-event capture. Candidate SHA256
12108d89f5fa6cec62a320015b9a8c645cb6eba15e336af93ccfa2b82c722757.
Portable test_sync_event.cpp passes packed field layout and truncation checks.
Wine session 49874 tests both callback register argument paths and register
preservation; poll before recompiling the in-use fixture. A later source edit
adds an unreadable-pointer case, which will require fixture rebuild after
session 49874 ends. Python test session 97416 checks decoding the metadata.
Session 97416 completed: all 5 Python tests passed, including signed event ID
and preservation in decoded JSON. Build and portable event tests also passed.
Runtime fixture session 49874 remained live at last poll; do not restart it
or replace its executable until it exits.

Locomotor investigation: ILocomotion interface is in Ares/YRpp/Interfaces.h,
class implementations in Ares/YRpp/*LocomotionClass.h (no Locomotor/ folder).
Report invokes stdcall getters at vtable+0xBC/+0xC0/+0xC4 on Foot+0x674.
Avoid treating every rdata triple of ret-4 functions as a vtable: scan produces
many shifted false positives. Need constructor/COM vtable evidence or audited
getter byte patterns before classifying and archiving external movement fields.

Current-facing increment: NativeFacing.h computes exact 32-bit DirStruct plus
native facing256 rounding and readable compass label. C++ overflow semantics
are explicit; Python and the compiled C++ helper were both differential-tested
against pinned EXE machine code via Unicorn for 1003 states (including signed
timer/angle/speed boundaries). Six Python tests and C++ readable test passed.
Latest compile session 10048 writes Fuck_RE.facing.dll (separate candidate to
avoid replacing the DLL still loaded by runtime session 49874).
At last inspection runtime PID 265894 was still alive; its DEBUG grew to
616343 bytes and ended mid CRC listing, consistent with ongoing slow I/O.
Do not mistake that truncated in-progress report for a completed dump or
restart while that specific process is still alive.

Motion increment: frame tail after native globals now optionally carries
magic 0x33434F4C, count, and six words per vehicle: object address, locomotor
interface address, valid mask, track number, track index, speed accumulator.
Readable output uses TrkNum/TrkInd/SpdAcc; decoder retains signed values and
None for invalid fields. Old frames without motion remain supported.
Audited getters: Drive 0x4B4C00/10/20; Ship 0x6A4230/40/50, bytes
8B4424048B40xxC20400 (xx=54/58/48). Defaults 0x4B6670/80/90 return -1.
Live code-byte verification refuses patched methods rather than guessing.
Portable test_locomotor.cpp tests fields, invalid pointers, unknown methods,
and mutated code rejection. Six Python tests and readable regression passed.
Compile session 4212 produces Fuck_RE.motion.dll, separate from the DLL
still in use by event smoke session 49874. Root DLL is not updated.
Next: validate this extension through the Windows fixture with synthetic
native getters/vehicle data and exact getter differential tests, then complete
remaining native checksum and player/navigation fields. Do not count partial
getter whitelist as full runtime coverage.

Motion verification continuation:
- tests/test_fuck_re_locomotor.py compares compiled C++ reader and signature
  checks against 9 actual EXE getters using Unicorn, 27 value cases and 9
  modified-code rejections. Passed.
- Event smoke session 49874 finally completed exit 0: both callback arguments
  and unchanged registers passed. Later source unreadable-pointer assertion
  was not in that binary; still needs rerun.
- test_windows_motion.cpp owns a dedicated 8-MiB .fixture section in its
  0x400000-based PE to provide native getter and global addresses safely.
  Initial VirtualAlloc attempts failed due Wine's existing low mappings;
  final fixture does not overwrite mappings belonging to another module.
- Built with -static -Wl,--image-base,0x400000, executable under
  /tmp/fuck-re-motion-smoke; uses copy of Fuck_RE.motion.dll. Session 47614
  passed: 40 complete frames, no normal disk writes, readable motion export.
  Independent decoder asserted every frame's exact track/index/speed and
  issues=0. This is synthetic runtime evidence, not a real-game parity result.
- Root production DLL still unchanged. Remaining full scope: native object
  checksums, full navigation/player/net metadata, all runtime type coverage,
  actual frame-phase coverage and live validation.

Checksum increment:
- NativeChecksum.h implements the verified native accumulator word/bool paths.
  tests/test_fuck_re_checksum.py compiles the actual C++ helper and compares
  all 12 state bytes after 509 operations against EXE 0x4A1D50/0x4A1CA0
  executed in Unicorn; passed. Low input byte is normalized for bool.
- Native 0x4A1DE0 pads the partial buffer but does not commit its projected
  return CRC; report printf receives the accumulator as 12 stack bytes and
  %08x prints the first word (committed Value), not GetValue projection.
  Reset is at category transitions (e.g. allocation at 0x64F361–0x64F383),
  not each object. Preserve cumulative seed/order.
- audit_checksums.py produces .temp/fuck-re-build/checksum-audit.json:
  69 vtable roots, 75 statically reachable functions. Follows conditional
  branches and NPSE jump islands, records unresolved indirect calls and
  direct logging/RNG calls. It is an inventory, not a side-effect proof.
- NativeChecksum is not yet connected as complete object checksum output.
  Next work must reconstruct object field sequences / referenced data from
  that inventory and compare them to native routines, including NPSE paths.
  Factory 0x4CA430 is the known logging path and must not be blindly called.
  Goal remains active; no root DLL deployment in this increment.

Object CRC integration increment:
- NativeChecksum adds short and string/buffer paths. Expanded 509-operation
  differential test against the EXE checks all 12 accumulator bytes; passed.
- NativeObjectChecksum.h implements complete native sequences for RTTI
  Side(28), ScriptType(27), TaskForce(33), SmudgeType(30), EMPulse(55),
  LightSource(54), including Abstract and AbstractType bases.
- tests/test_fuck_re_object_checksum.py runs compiled C++ and actual native
  functions for 20 objects per category (120 total), retaining accumulator
  across objects and resetting between categories. Compares all state bytes
  and verifies native routines do not modify synthetic object bytes.
  Unsupported/truncated input leaves accumulator unchanged. Passed.
- ReadableHistory emits native_crc category/index/value/cumulative=1 for
  supported categories. Once any member is unresolved, remaining CRCs in the
  category are unavailable (cannot pretend the cumulative prefix is known).
  This does not implement the other categories. Unit/Building/House and
  NPSE-sensitive objects remain major required work.
- C++ readable regression and both checksum Python suites passed.
  Compile session 5618 creates Fuck_RE.crc.dll without production deployment.
- These values follow pinned native algorithms; later runtime function patches
  still need explicit identity/coverage validation. Do not claim native parity
  for patched algorithms solely from a matching object vtable.

CRC expansion:
- Complete sequences added for Script(26) 0x6914E0, BulletType(9)
  0x46C560 and AnimType(5) 0x4289D0. Double fields are copied as 8 bytes
  through one buffer update, matching 0x4A1D90; not converted or rounded.
- Native object differential suite now covers 9 classes / 180 cumulative
  objects, and passes. These three extend the existing six, not replace them.
- test_readable_crc.cpp verifies real category/index output and propagation
  of unavailable after a missing member, so subsequent CRCs are never
  calculated with an invented cumulative prefix.
- Compile session 14954 builds latest Fuck_RE.crc.dll; production root DLL
  remains unchanged. Main Techno/House/object dependency sequences still pending.

Techno external-array increment:
- Audited Radio checksum 0x65AB10: object+0xE4 points to array, count+0xE8.
  Techno 0x70C270 uses arrays+0x444 and +0x45C with count+0x468, and
  array+0x474 with count+0x480. These are now captured for all four Techno
  classes by ExternalState.h, with count/address overflow/read-failure checks.
- Frame tail after motion: 0x33545845, block count, then address/byte-length/
  payload for each external array. Decoder preserves exact bytes; readable
  dump prints words in order. Includes null entries without normalization.
- Portable test_external_state passes normal arrays, invalid counts, overflow,
  failed reads. Five history Python tests and readable test pass; candidate
  Fuck_RE.external.dll compiled successfully via session 69546.
- This is a prerequisite, not complete Techno CRC. References may point to
  objects outside current native group capture; must resolve and archive their
  Fetch_ID/RTTI semantics. Native current frame and session mode are also
  inputs (0xA8ED84 / 0xA8B238), and Foot uses coordinate lengths with native
  floating conversions. Do not replace these with ad hoc pointer hashes.
- CRC class audit shows Techno base 0x70C270 -> Radio 0x65AB10 -> Mission
  0x5B3970 -> Object 0x5F6250 -> Abstract 0x410410. Unit 0x744640 adds
  type RTTI/Fetch_ID, optional 0x6C8 reference, and additional fields.
- Root DLL remains unchanged; full acceptance remains open.

Object/Mission shared CRC increment (2026-11-25):
- NativeBaseChecksum.h reconstructs ObjectClass 0x5F6250 and MissionClass
  0x5B3970 from archived bytes, explicit session mode/current frame and a
  reference-ID resolver. Includes NPSE 0xC4C3F3 conditional extra fields,
  null/non-null references and signed timer comparison with wrapping arithmetic.
- tests/test_fuck_re_base_checksum.py executes the actual pinned EXE routines
  including the NPSE island and native Fetch_ID 0x410220. Across 180 cumulative
  Object/Mission cases, sessions 0/3/5 and boundary timers, all 12 checksum
  state bytes match; object memory remains unchanged. Truncation/unresolved
  references preserve the previous accumulator and return unavailable. Passed.
- Native Fetch_ID receives secondary interface pointer object+4, reads +0xC,
  hence returns object+0x10. Runtime secondary vtable/method verification and
  capture of referenced identities remain necessary before using the resolver
  in production. Do not substitute arbitrary pointer hashes or guessed IDs.
- This helper is a shared prefix, NOT a complete Unit/Infantry/Building/Aircraft
  checksum and is not yet connected to report output. Derived CRC and reference
  archival work remains. Production root DLL has not been replaced.
- Earlier SessionType addition appends word 263 to global payload; decoder and
  readable output accept legacy 262-word and new 263-word payloads. CRC history
  remains words 6..261; SessionType is word 262.

Reference identity archival increment:
- ReferenceIdentity.h reads Fetch_ID and RTTI results without game calls. It
  verifies the actual secondary-interface getter bytes (8B4424048B400CC20400)
  and primary RTTI constant-return bytes (B8 imm32 C3) before accepting values.
  Invalid/modified/unreadable getters have independent unavailable bits.
- CaptureFrame now collects Object +0x30/+0x34 references and Radio +0xE4
  array members for four Techno classes, deduplicates/sorts addresses, and
  archives address/valid-mask/UID/RTTI in optional tail 0x33464552. References
  need not belong to any of the captured global object groups.
- Decoder exposes references with None for unavailable fields. ReadableHistory
  emits reference lines from archived values only. Failed identities increment
  frame issues. Legacy frames without this tail remain readable.
- Portable identity test passed valid/null/unreadable/modified-getter and
  overflow cases; 7 Python history tests passed including extension/truncation;
  readable HIND regression also checks both valid and unavailable reference
  output. Candidate Fuck_RE.references.dll builds with warnings as errors.
- Scope is intentionally explicit: this increment supplies only the audited
  Object/Radio references. Other Techno/Foot/type references and complete
  derived CRC sequences remain unfinished; no claim of full native parity.
  New capture path still needs a Windows fixture/live-game validation.
  Root DLL and historical DEBUG remain unchanged.
