# Homing Research

Executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.

`homing.py` ports the continuous speed/course-lock stage at
`0x4668D9..0x466B0C` and turn-rate calculation at `0x466BC5..0x466CB4`.
Ruleset 17 now composes ordinary positive-height flat-ground guided flight in
the battle runtime. See `HOMING_RUNTIME.md` for support boundaries and runtime
checks. Pending-integration notes below record earlier research stages; special
projectile classes and full original map/engine behavior remain unfinished.

`homing_proximity` ports `0x466DB1..0x466E6B`. Contact and the pending
detonation flag are set when the guidance distance is at most half the new
3D speed, or the bullet's virtual height is nonpositive. Positive-height
contact snaps the pending position to a valid target unless Airburst is set.
The height query uses the bullet's current state, not the pending guidance Z.
`homing_proximity_probe` verifies 960 original-instruction cases, including
the exact half-speed boundary, zero velocity, height signs and invalid aim.
The 16 connected trajectories (480 frames) also compare final position,
contact and pending detonation after guidance. Later map collision, Arm gates
and actual detonation remain outside these probes and are not yet integrated.

`homing_approach_gain` and `HomingApproach` port the following connected
`0x466EB6..0x467032` branch. The old and pending position each produce a
truncated approximate 3D distance to the same aim; signed subtraction yields
the progress sample. While course-locked, the accumulator is unchanged.
The first 60 unlocked samples increment the sample count and accumulate gain.
Later updates multiply by the EXE double `0.9833333333333333` before adding
the new gain. A resulting value in `[0, 60)` sets contact and pending
detonation unless Airburst or VeryHigh is enabled. Negative accumulated
progress alone does not select this branch. `homing_approach_probe` executes
960 connected cases, checking computed gain, count, exact accumulated double
and both contact/detonation flags. This remains research code; the safety
altitude branch for invalid aim, bridge crossing and later Bullet AI gates
still need to be connected before replacing runtime timed homing impacts.

`homing_safety_contact` now ports the invalid-aim altitude gate at
`0x466E6B..0x466EB6`: height at least Rules+0x5A0
(`MissileSafetyAltitude`, 750 in the local INI) sets contact and pending
detonation only for invalid target coordinates. `homing_bridge_crossing`
ports `0x467032..0x4670C3`. Pending detonation skips map queries. Otherwise
the current cell's bridge bit 0x100 is checked first, the previous cell is
queried only if needed, and effective bridge plane is terrain height plus
global bridge offset. A strict crossing in either direction snaps Z and sets
contact/detonation; an endpoint exactly on the plane does not. The 56 safety
and 432 bridge fixtures execute original instructions and verify query order,
coordinates, final position and flags. Terrain/height callbacks remain explicit
fixtures, not recovered map implementations. The continuous trajectory probe
now executes through this bridge gate and compares the approach accumulator.

`homing_post_move_contact` ports the common Bullet collision predicate at
`0x468C86..0x468D7F`, called after location writeback. It reports contact
when virtual height is at most negative four level heights; or AA is enabled,
the target coordinate Z is above the bullet, and height is strictly negative;
or Level is enabled and the cell's virtual +0x50 returns true; or AG is
enabled, the target's virtual +0x54 reports in-air and the engine distance
query returns strictly less than 128. The ordering and short-circuiting are
preserved by the predicate. Map lookup, virtual height/classification and
distance implementations remain external inputs. `homing_post_move_probe`
executes the complete `0x468BB0` function with SubjectToCliffs/Walls disabled
over 1344 fixtures and checks its return, copied position and stack cleanup.
This does not validate the separate `0x4CC360` cliff/wall obstacle algorithm
or its placement in the complete Bullet AI lifecycle, and is not yet runtime
integration.

`tools/homing_ini_audit.py` records static literal references and adjacent
instructions separately from execution probes. Bullet INI reads store
Acceleration at +0x2D0 (`0x46BF90`), CourseLockDuration at +0x2E0
(`0x46BF55`), VeryHigh at +0x299 (`0x46C04C`) and Level at +0x29D
(`0x46C09A`). Rules reads store MissileROTVar at +0x598 (`0x66EC3C`)
and MissileSafetyAltitude at +0x5A0 (`0x66EC5C`). This establishes the
key/field relationships statically, not complete defaults or INI parsing.
Audit evidence is `evidence/engine/homing-ini-audit.json`.

`homing_parameters_probe` additionally executes local constructor blocks and
18 INI field-read cases with explicit read callbacks. It confirms acceleration
3, lock duration 0, VeryHigh/Level false, global MissileROTVar .25 and global
MissileSafetyAltitude 500 before INI overrides. The integer and boolean read
blocks pass the stored field as the default. Global defaults are executed at
`0x665DAC..0x665DD3` with the constructor's zero EBX supplied explicitly;
the full constructors and the INI text parser are outside this probe.
The weapon compiler now preserves these parameters, AA/AG and cliff/wall
flags as explicit descriptor fields; local General safety altitude 750 takes
precedence over the constructor default. Runtime homing integration is still
pending, including ground-target death's cell-target replacement.

Horizontal guidance now ports `0x5B2493..0x5B25C0`: current and desired
headings are quantized by the engine atan table, stepped using signed 16-bit
angles, then converted back to XY velocity using the original sine/cosine
lookup and approximate horizontal magnitude. A zero XY vector receives X=100
before reconstruction; Z remains unchanged at this stage.

The complete pitch angle stepping helper `0x5B29C0` is also ported, including
signed wraparound, negative steps and its reached-tolerance return value.
This helper does not determine the desired pitch or terrain avoidance policy.

`homing_pitch_velocity` ports the complete `0x5B2A30` function. It removes the
old quantized pitch from XY using the engine cosine table, applies the new
pitch, and reconstructs Z from the approximate original 3D magnitude. It
preserves the original zero-old-angle branch and arithmetic order.

`homing_direct_guidance` combines yaw, desired target pitch, signed wrapped
`(turn+256)/2` stepping, and velocity reconstruction. The original continuous
`0x5B2493..0x5B28F1` block matches this port with the aircraft-target flag set,
both with and without Level. This is the direct-target branch, not the
far-ground terrain avoidance strategy or the complete flight update.

`homing_guidance_orientation` now also ports the far-ground branch, including
the six-truncated-velocity-step map query, bridge height adjustment supplied by
the query, distance-dependent clearance, position Z correction by 18 outside
the +/-20 threshold, and the 0x2000/0x4800/0x4000 pitch goals. Aircraft,
Airburst, VeryHigh and Level branches retain their original gates.

`homing_guidance` ports the complete `0x5B20F0` function with explicit terrain
callbacks. Valid targets advance integer position using the old velocity
before calculating target delta and steering. An invalid target, represented
by None in the port, steers toward pitch 0x2000 first and moves using the new
velocity. The returned proximity distance quarters delta Z (or zeroes it for
Airburst) on the valid-target path. The invalid-target return retains the low
signed 32 bits of the original conversion. Near-vertical invalid-target
fixtures can amplify XY severely through the original quantized cosine
division; the port preserves this observed result rather than clamping it.

The original speed stage uses approximate vector magnitude. With no explicit
CourseLockDuration, maximum speed >=40 releases course lock; slower projectiles
release it when maximum <= current speed+0.5. While still locked with no explicit
duration, acceleration is one on even global frames and zero on odd frames.
An explicit duration advances the lock counter and uses configured acceleration.
Overspeed deceleration subtracts the signed integer half-acceleration, truncating
toward zero. Zero vectors on a rescale path receive the original X=100 fallback.
Unchanged vectors retain their bits.

Turn rate uses signed 32-bit frame+object ID, signed remainder modulo 15,
the engine sine lookup and MissileROTVar. Integer approximate target distance
strictly below 256 multiplies the already-truncated turn rate by 1.5.

## Launch Initialization

`homing_fireat_velocity` now ports the ordinary nonarcing homing FireAt chain
from `0x6FE947` through `0x6FF000`, given the heading returned by the firer's
virtual query and final aim delta. Positive ROT uses that heading instead of
quantizing the target direction. The ordinary nonradial initial scale becomes
one. Pitch stays neutral through an absolute height difference of 200; above
that threshold the original float-input atan lookup uses abs(height)-20 and
horizontal distance clamped to at least 0.05, then restores the height sign.

`homing_move_to_velocity` ports `0x468A98..0x468B5D`: positive ROT normalizes
the incoming vector to length one using the engine approximate magnitude and
chopped arithmetic, with a zero-vector X=100 fallback. The original constructor
local block `0x4663A8..0x4663D1` confirms course lock=true and lock counter=0,
matching the initial `HomingSpeed` state.

These launch fixtures exclude radial fire, Dropping, Vertical, Arcing,
inaccurate scatter and the special building-height aim override. Heading and
type virtual-query results are supplied explicitly; the fixtures do not prove
all original caller target/heading selection or complete Bullet::MoveTo.

## Evidence

- `tools/homing_speed_probe.py`: 3000 independent/sequential original-instruction
  cases, including negative inputs, zero vectors, speed boundaries and lock expiry.
- `tools/homing_turn_probe.py`: 1920 original-instruction cases, including signed
  frame overflow, variation and near-target boundaries.
- `tools/homing_yaw_probe.py`: 392 cases executing the continuous original yaw
  and XY reconstruction block. Both heading and all velocity components match
  exactly, including zero vectors, signed angular boundaries and negative steps.
- `tools/homing_angle_probe.py`: 729 cases executing the complete pitch angle
  step helper, checking the written angle, return flag and callee stack cleanup.
- `tools/homing_pitch_probe.py`: 644 complete original velocity reconstruction
  calls, including 500 seeded random inputs, vertical and zero vectors and
  pitch boundaries. All three output doubles match exactly.
- `tools/homing_direct_probe.py`: 784 continuous original yaw/pitch/rebuild
  cases with aircraft-target fixtures and both Level settings. This checks
  the composed port, not only individual helper calls.
- `tools/homing_terrain_probe.py`: 1268 connected orientation cases covering
  near/far gates, all four flags, height thresholds, bridge fixtures and random
  inputs. Map query coordinates, corrected positions and all velocity doubles
  match exactly.
- `tools/homing_full_probe.py`: 1652 complete original guidance calls with
  valid and invalid target fixtures, all flags, zero/vertical velocities,
  terrain/bridge fixtures and seeded random inputs. Position, velocity,
  signed proximity return and map queries match; callee stack cleanup is checked.
- `tools/homing_launch_probe.py`: 560 original connected ordinary homing
  FireAt/MoveTo cases across headings, speed, ROT and +/-200 height boundaries;
  104 additional zero/axis/seeded-random normalization cases, plus constructor
  lock/counter initialization. Original instruction bytes and precise fixture
  scope are retained in `homing-launch-probe.json`.
- `tools/homing_guidance_probe.py`: 16 connected original speed/guidance/proximity
  trajectories, 480 frames. Target position changes after frame 15. It executes
  the full `0x5B20F0` function with empty flat map-query fixtures. The composed
  speed/lock/turn/guidance port now matches accelerated velocity, course lock,
  guidance position and velocity at the original instruction boundaries on
  every frame. Later caller contact behavior is still recorded, not ported here.

JSON under `evidence/engine/homing-*-probe.json` retains instruction bytes,
fixture inputs, outputs and scope. The connected trajectory probe asserts stack
balance, finite bounded velocity and one guidance call per update. Its object ID
virtual method is stdcall and consumes the explicit interface pointer; failing
to clean that argument shifted the velocity pointer in an earlier fixture.
The fixture was corrected before retaining the current trajectories.

## Remaining Work

The connected trajectory checks now establish port agreement at the stated
boundaries, using synthetic object and map queries. They do not establish
live-game equivalence or complete homing weapons. Special FireAt launch paths,
the full MoveTo caller, later collision, Arm/detonation and virtual coordinate
queries still need reconstruction and integration. Ordinary nonarcing launch,
positive-ROT normalization and course-lock initialization are now verified
within the preceding scope. Runtime homing shots currently retain the provisional
timed-impact scheduler. Ruleset remains 16 and no runtime package change follows
from this research-only update.

Latest component verification: `conda run -n waw2 python -m pytest
zizouqi/tests/test_homing.py -q` reports **14 passed in 13.91s**. This is not a
full-suite or live-game equivalence result.
