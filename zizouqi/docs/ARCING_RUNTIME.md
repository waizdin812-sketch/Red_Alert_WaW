# Flat-Arena Arcing Flight

Ruleset 15 corrects the ground path's firer condition and float32 velocity
reflection/scaling; see `GROUND_UPDATE.md`. It also connects the now fully
probed Lobber selector. The original ruleset 14 integration is described below.

Ruleset 14 connects ordinary nonsteering arcing shots to live flight state.
The attack starts at FireFLH coordinates, aiming at the target's ground position
in the flat arena. Speed is calculated by the existing FireAt distance helper.
`ArcingFlight` composes the previously EXE-verified capped-speed launch chain,
gravity-before-movement update, integer position writeback, plane contact,
stored target-cell check, Arm check/caller gate, target snap and damage decay.

The server retains each projectile until collision or fuse detonation. Its
snapshot contains live world position/velocity and stable shot ID; both Qt
clients render that state. The second seat rotates XY position and velocity
without changing altitude. These shots no longer use the renderer's fixed
48-pixel arc or a scheduled impact deadline.

On detonation, splash candidates are selected at the explosion's actual XY
position, using INI CellSpread and the existing damage helper. The original
target is not exempt from this spatial check. With zero spread the arena's
point entities require coincident coordinates; complete engine object geometry
and damage-area enumeration remain to be reconstructed. Damage degeneration
updates the shot, preserving the shared weapon definition.

## Evidence

- `tests/test_flight.py`: real MTNK FLH launch, first-frame state, stationary
  impact, moving target escape, fractional tick consistency, solver failure.
- `tests/test_turret.py`: second-seat projectile position/velocity transform
  and server-state immutability.
- `tools/flight_check.py`: live battle and real VXL/SHP Qt render, 11 flight
  frames and 75 damage from the current 105mm/AP INI descriptor.
- `evidence/engine/flight-check.json`: live positions, velocities, events,
  damage and scope. `evidence/flight-path.gif` is slowed down for inspection.
- Existing component instruction evidence remains in the launch, FLH,
  projectile initialization/contact/fuse documents and corresponding probes.

## Limits

This is runtime integration of verified component branches, not a full original
Bullet AI call or original-game frame capture equivalence. The arena supplies
ground Z=0 and target Z=0. GetFLH render-coordinate and target-coordinate virtual
queries, object geometry, terrain, bridges and ground reflection matrices are
not reconstructed in full. The flat ground component now follows the firer
condition and null-firer matrix arithmetic; bridges, slopes and earlier/later
collision selection remain incomplete.

ROT, Vertical, Dropping, Inaccurate, Airburst, Proximity and radial variants are
excluded from this arcing path. Failed pitch solutions explicitly return None.
Those shots still use the earlier provisional scheduler, including its timed
impact behavior. AlternateFLH and other unsupported muzzle paths likewise
remain provisional. The integration does not prove complete special weapons,
ReceiveDamage modifiers, immunities, scatter, steering or particles.

The flat-arena Lobber choice reads WeaponType's Lobber flag. Inspection
of `0x70D590` shows it obtains the selected weapon through virtual slot +0x3F8,
reads weapon+0x12E and additionally enables the high arc when a current target
is higher than the source and its vertical difference exceeds the integer
approximate horizontal distance. That elevated-target branch is not used by
this flat arena. `tools/lobber_probe.py` now executes the complete selector
over 80 cases with weapon-slot and target-coordinate virtual queries supplied
as explicit fixtures. The function body and original math calls execute intact;
this does not verify the real virtual-query implementations. Evidence is in
`evidence/engine/lobber-probe.json`, including the approximate-distance boundary
where horizontal distance 129 truncates to 128 and changes the override.
INI read instructions at `0x77273C` use the `Lobber` string at `0x849360`
and write WeaponType+0x12E; this connects the compiled flag to the selector's
field rather than relying only on the repository class declaration.
