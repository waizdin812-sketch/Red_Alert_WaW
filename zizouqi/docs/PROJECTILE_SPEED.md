# Weapon speed reconstruction

Executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.

Reproduce with
`conda run -n waw2 python -m zizouqi.tools.projectile_speed_probe`.
Evidence, instruction bytes and input/output cases are retained in
`evidence/engine/projectile-speed-probe.json`.

## Verified behavior

`0x7729F0` recalculates weapon Speed when its Projectile pointer exists and
Projectile ROT is zero. Otherwise it leaves the original Speed unchanged.
The ordinary calculation at `0x48AB90` uses Range (leptons), Rules Gravity,
and the double constant 1.2, then applies the game's approximate square root
and integer conversion. Floater uses half gravity through `0x48ACF0`.

Rules constructor `0x6674D6` initializes Gravity to 3. This repository's
`[AudioVisual]Gravity=6` overrides it. Weapon constructor `0x771CA3` initializes
Speed to zero; the previous game fallback of 100 was not the executable default.

The square-root routine `0x4CAC40` converts its input to float32 and indexes
a 16384-entry mantissa table at `0x8650BC`. Every entry matches
`int((sqrt(normalized)-1)*8388608)` for the corresponding normalized value.
This reconstructs the original table without distributing executable bytes
or requiring an emulator in the running game. Negative inputs use their absolute
value, as the actual helper does.

The current integer conversion helper `0x7C5F00` loads control word 0xE7F and
does not restore the caller's control word. Speed probes explicitly use this
53-bit, round-toward-zero mode. The port reproduces truncation after each
multiply and the float32 conversion. For example, Range=1536, Gravity=10,
Floater=yes produces speed 95, while default Python rounding produces 96.

2100 complete calls to the actual speed routine match the port, covering
different initial speeds, ranges, gravity, missing projectiles, ROT and Floater.
All 16384 square-root table entries are checked independently.

## Game Integration

Compiled weapon descriptors now preserve `engine_speed` in leptons per engine
frame and effective `gravity`. The existing flight scheduler receives
`speed = engine_speed * SIMULATION_FPS / 256` in cells per application second.
This replaces the arbitrary Speed/5 conversion. Ruleset version is now 11.
Damage, costs and other weapon parameters continue to originate in loaded INI.
The real MTNK 105mm weapon has Range=5.75, configured Speed=40 and Gravity=6;
the executable calculation produces 102 leptons/frame (23.90625 cells/second
at this application's configured simulation rate). A real-resource test checks
this path, including the AudioVisual section lookup.

FireAt calls a second function, `0x773070`, at `0x6FE53A`: it calculates Speed
from the current horizontal source-to-target distance, not weapon Range.
Its missing-projectile and steering branches preserve the stored Speed.
An additional 2100 actual calls match this function. The scheduler now calls
`firing_speed` for each shot and preserves `launch_speed` in attack events;
the descriptor's range-derived `engine_speed` is not overwritten. Actual MTNK
speeds are 60 at 2 cells, 95 at 5 cells, and 102 at 5.75 cells. Current source
and target coordinates remain unit positions; full FLH is not yet integrated.

## Remaining

The speed routine does not determine the entire projectile trajectory. Launch
velocity, FLH/source height, arcing, acceleration, steering, speed variation,
target prediction, collision, fuse and detonation still need reconstruction.
The current scheduler still travels toward the launch-time target position;
its arcing drawing uses a provisional height. Its positive speed floor also
remains provisional for zero-speed/special projectiles. Converting units to
cells/second does not prove original-game time or trajectory equivalence.

Other floating-point code, especially damage helper boundary cases and INI
float storage, needs additional checks under the observed control word. Existing
damage probe results establish their tested inputs, not all floating-point
rounding combinations.
