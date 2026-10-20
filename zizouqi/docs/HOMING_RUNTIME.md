# Ordinary Homing Runtime

Ruleset 18 additionally connects IFV's numbered weapon FLH to this runtime;
see `MULTIWEAPON.md` for selection/fallback evidence and current limits.

Ruleset 17 connects `HomingFlight` to authoritative battle steps and projectile
snapshots. It composes the EXE-verified launch normalization, course lock,
acceleration, varied turn rate, complete guidance, proximity contact, progress
accumulator, post-move checks, Arm gate, target snap and damage degeneration.
Impact time is determined by these states, not the old scheduled timestamp.
Damage continues through the compiled INI warhead modifiers and impact radius.

This path requires a known FLH above the flat ground and positive ROT. It
excludes Arcing, Dropping, Vertical, Inaccurate, Airburst, Proximity, Level and
radial launches. Those unsupported paths still retain their previous behavior.
The arena has no cliffs, walls, bridges or elevated terrain; this integration
does not claim to implement the original map or obstacle algorithms. Animation
timing, special warheads, passenger-driven IFV transformations and complete ReceiveDamage remain
unfinished. No unsupported launch is silently assigned invented FLH height.

Each projectile uses its authoritative shot event ID for deterministic turn
variation; original-game object allocation IDs are not reproduced. The tested
source heading is supplied by the autochess unit's current turret/body heading.
INI Acceleration, CourseLockDuration, MissileROTVar and VeryHigh affect flight.
The stored Arm target stays at launch aim, as in BulletData initialization;
the guidance target follows the current target position.

When a ground target dies, the battle supplies its current death position and
the flight switches once to the original cell-center target rule. It does not
retarget another enemy. Empty cell (0, 0) yields invalid aim; invalid aim follows
the guidance and MissileSafetyAltitude branches. Aircraft target loss and
aircraft launch/height handling are outside this ground-unit integration.

`homing_target_loss_probe` executes both original LoseTarget and the relevant
target-removal notification branch in 384 cases. It also executes the empty
cell initializer and 24 actual Cell coordinate queries, with explicit map and
terrain callback results. These establish truncation toward zero, signed
16-bit cells, the empty sentinel, cell centers and bridge-coordinate adjustment.

The connected original guidance probe compares the actual runtime flight at
480 frame boundaries, in addition to its individual component comparisons.
These trajectories do not cover the entire Bullet AI or the entire game.
`test_homing_flight.py` exercises real FTIGER descriptors, moving targets,
death-cell replacement, INI damage, snapshots, fractional ticks, acceleration
overrides, and rejection of unsupported launch classes.

Verification on 2026-10-18: full tests 111 passed in 195.79s before the
additional visual-direction assertion; subsequent homing/flight/network
selection 32 passed in 21.70s. The real HMUM renderer records 31 flight frames
and 75 damage, with a moving target and changing SHP direction, in
`evidence/homing-path.gif`, `homing-midpoint.png` and `engine/homing-check.json`.
The real two-Qt-client FTIGER check passed purchase, private deployment,
disconnect/resume, guided projectile snapshots, combat results and next-round
library/economy. These are local checks, not internet or original-game capture
equivalence.

The ruleset 17 server catalog was exported, the PyInstaller build passed and
the rebuilt Windows executable loaded assets, captured the desktop and exited
with code 0. `play.cmd` points to this updated build.
