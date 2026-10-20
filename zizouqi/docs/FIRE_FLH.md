# FireFLH And World Muzzle Coordinates

Executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.

## Original Function

`0x6F3AD0` selects the slot FLH and adds the supplied local offset. For Foot
objects with a locomotor it obtains Draw_Matrix and the current body facing.
Without that matrix, it starts from identity. It translates by the ART
TurretOffset along local X, then rotates around Z by turret heading relative
to body heading (or absolute turret heading without a locomotor).

Both headings use `(((raw16 >> 10)+1) >> 1) & 31`; radians are
`(direction-8)*-0.19634954084936207`. The two radians are calculated separately
before subtraction. Matrix rotation receives a float32 angle, uses the engine
sine/cosine tables and stores float32 components. Translation uses original x87
operation order and truncated float32 stores. Replacing this with math.sin/cos
or exact geometric rotations can change the final integer lepton coordinates.

The function translates the local FLH, negating lateral L on odd effective
CurrentBurstIndex. It truncates the final translation, mirrors matrix-space Y
back to world Y and adds the object's virtual render coordinates. The queried
render position, locomotor matrix and slot selection must be explicit inputs;
this helper does not infer them from a sprite's bounding box.

`geometry.muzzle_coords` ports this arithmetic. `flat_draw_matrix` ports
`0x55A730`. Original flat, untilted Drive Draw_Matrix at `0x4AFF60` calls that
base matrix and composes with identity when there is no ramp transition/ramp.

## WAW Patches

Type+0x58D is UseAlternateFLH, read at `0x71374C` from string `0xBA4CCA`.
It is not Gunner (the standard Gunner read writes Type+0x805). The patch at
`0xC2D51F` selects alternate FLH by the burst index when UseAlternateFLH is set;
negative slots cycle through five alternate offsets. It suppresses normal
odd/even mirroring. This alternate path is not yet integrated into combat.

`0xC2D17D` examines rearm timer state. When start != -1 and either duration or
stored remaining time is positive, signed(frame-start-1)>duration resets the
live CurrentBurstIndex to zero before lateral mirroring. The one-frame grace,
inactive timer and signed wrap behavior are preserved by `effective_flh_burst`.

TurretOffset's ART read is at `0x715876..0x715894`, using the ART INI singleton
at `0x887180` and string `0x8433B0`. It writes Type+0x720.
Normal slot ART FLH reads are at `0x715D94..0x715E52`. Elite reads at
`0x715E94..0x715F56` pass the corresponding normal slot's FLH as the default;
the compiler preserves that elite fallback.

## Reproducible Evidence

```powershell
conda run -n waw2 python -m zizouqi.tools.flh_probe
```

The original full GetFLH routine matches the port in:

- 1536 cases with explicit identity, rotated, sloped and translated matrices,
  32 headings, three FLHs, two turret offsets and both burst parities.
- 1536 cases calling the original walking and flat/untilted driving matrix
  implementations, including independent body/turret headings. These matrices
  are not replaced by stubbed results.
- 48 rearm/burst cases comparing both world position and mutation of the live
  burst index, including signed frame wrap and the strict reset boundary.

`evidence/engine/flh-probe.json` retains input/output values, original bytes,
and the injected-query scope. Type, slot, turret-facing and render-coordinate
virtual queries are synthetic fixture inputs. This is original-instruction
emulation, not a capture of live gameplay.

## Runtime Integration

Ruleset 13 compiles local FLH, locomotor, UseAlternateFLH and ART TurretOffset
into weapon descriptors. The flat arena uses the verified walking/driving path
for those two locomotor GUIDs when UseAlternateFLH is false. Attack events carry
world-lepton `muzzle=(x,y,z)`; local and authoritative server battles use the
same calculation. Slot-1 clients rotate X/Y around the board center and retain
height. Muzzle flashes, projectile starts and beam starts render at this point.
Board height projection uses the board's cell scale, rather than a fixed -16px
muzzle offset. Unsupported locomotors/alternate FLH retain the provisional
renderer path, with muzzle=null in the event.

This does not yet change physical flight origin or hit timing: the scheduler
still uses timed impacts and a provisional visual arc. Ramps, rocking, other
locomotors, alternate FLH, prone infantry FLH and original target-coordinate
selection remain incomplete. This is a verified normal muzzle-position
integration, not complete projectile or SHP/VXL fidelity.
