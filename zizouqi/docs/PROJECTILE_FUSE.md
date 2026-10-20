# Bullet Arm State

Runtime update: ruleset 14 uses Arm and decay helpers in ordinary flat-arena
arcing flight. See `ARCING_RUNTIME.md`. Historical pending-integration notes
below describe the earlier scheduler; unsupported projectile classes still
retain provisional flight behavior.

Executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.
Reproduce: `conda run -n waw2 python -m zizouqi.tools.fuse_probe`.
Evidence, instruction bytes and inputs: `evidence/engine/fuse-probe.json`.

## Initialization And Selection

`0x4E1130` initializes BulletData. It starts both timers at the current frame,
sets the first timer duration to max(Arm, lifetime), and the second duration to
Arm. It stores the supplied target coordinates and the integer approximate
source-to-target distance as the initial previous-distance value.

MoveTo `0x468A3F..0x468A98` selects ProjectileType+0x2F0 (Arm) and passes a
lifetime of 2147483647. If the target's WhatAmI virtual query returns 2, it
instead uses Arm=0. The repository YRpp enum identifies type 2 as Aircraft;
the emulation injects the virtual-query return value explicitly.

12 initializations and 12 MoveTo selections match actual EXE calls, including
null target, Aircraft and other target types. Compiled descriptors now preserve
the actual INI Arm value as `arm_frames`.

## Stateful Checks

`0x4E11F0` first tests the Arm timer. A paused start of -1 uses the stored
duration without decrementing; active timers use signed 32-bit frame subtraction.
Before expiry it returns 0 and leaves the previous distance unchanged.

After expiry it measures the integer approximate 3D distance to the stored
target, then halves that integer, truncating:

- Half-distance below 32 returns 1 without updating previous distance.
- Otherwise, half-distance below 256 and greater than previous distance returns
  2 without updating previous distance.
- Otherwise it updates previous distance to the half-distance and returns 0.

The initialization stores full distance, whereas subsequent normal checks store
half-distance. This asymmetry is retained from the executable. 300 state checks
match, covering successive approach/overshoot positions, timer delays, paused
timers and signed frame-counter boundaries. Caller eligibility, first-timer
expiry behavior, actual target-coordinate queries and full Bullet AI remain
outside this probe. The fuse state machine is not yet connected to combat.

## Inviso And Runtime Correction

Projectile image availability does not determine physical flight. The constructor
at `0x46BC12` sets Inviso (Type+0x29E) to false. MoveTo tests that field at
`0x4688AF`; ordinary non-Inviso projectiles skip the Inviso-only section.
The zero-speed operation at `0x46898C..0x468A39` belongs to this Inviso path,
and does not zero all launched projectiles.

The previous scheduler inferred flight from the Image name. A real-resource
audit found 77 compiled weapon slots where that inference differed from Inviso.
For example, `ftsabot` uses `cannoninviso` with no image and no Inviso=yes:
it has Arm=200 and ROT=40, and still travels. The scheduler now uses actual
`has_projectile` and `inviso` fields. Image-free shots no longer become instant
hits, and their renderer no longer invents a visible projectile dot. The old
image-based path remains only for synthetic descriptors without compiled flags.

This correction does not replace the remaining provisional straight flight,
fixed visual arcs, positive speed floor, timed impact or incomplete collision.
Ruleset is 12, preventing older clients from silently sharing these changed rules.

## Arm Caller And Detonation Eligibility

`0x467C0C..0x467CCA` calls the Arm helper only for ROT>0 or Ranged=yes.
Other projectiles use state 0 without calling or updating the helper. The
firer's type JumpJet flag converts Arm result 2 to 1. Dropping=yes suppresses
detonation based solely on Arm; an earlier collision flag still selects the
detonation path. With no collision, a non-Dropping projectile selects that path
when its effective Arm state is nonzero.

The detonation path considers target snap only when there is a target object
and either effective state is 1 or the earlier target-cell flag is set.
Airburst, Proximity and distance still have their own subsequent snap tests.
This gate alone does not prove a damage victim, explosion location or damage.

INI read/write evidence identifies Ranged at Type+0x2A0, Dropping at +0x29C
and firer JumpJet at TechnoType+0xD94. In particular, Ranged must not be
confused with Dropping based on the field's proximity to other booleans.

`tools/fuse_gate_probe.py` executes these original instructions over 864 cases,
including absent firer/target, negative/zero/positive ROT, all Arm results,
Dropping, Ranged, collision and target-cell flags. It injects Arm return values
and the virtual firer-type query, and checks both call counts and exit branches.
The Arm implementation itself has a separate probe above. Evidence is retained
in `evidence/engine/fuse-gate-probe.json`; the port is `projectile_fuse_gate`.

## WAW Projectile Damage Degeneration

The continuing-flight branch checks Degenerates at Type+0x2A6. The jump at
`0x467C9A` enters the current EXE's patch at `0xC2FAF0`. It operates on the
projectile's live damage at Bullet+0x6C, not a global weapon definition.

The INI read chain at `0xC31700` reads DegenerateAmount to Type+0x2FC and
DegenerateLimit to +0x300. Constructor patch `0xC31B00` defaults them to 0
and 5. With amount>0, damage above the configured limit is reduced by amount,
using signed 32-bit subtraction, then clamped to the limit. Damage already at
or below the limit stays unchanged. With amount<=0, the original path subtracts
1 only when damage>5, ignoring the configured limit.

The same probe checks 225 damage/amount/limit combinations by executing the
caller through this patch, including negative values and signed boundaries.
The port is `weapons.degenerate_damage`. Reproduce both sets with:

```powershell
conda run -n waw2 python -m zizouqi.tools.fuse_gate_probe
```

These new helpers are not yet connected to the provisional timed-impact
scheduler. Complete flight integration still requires launch coordinates,
steering, ground/bridge/object collision and the later detonation paths.
