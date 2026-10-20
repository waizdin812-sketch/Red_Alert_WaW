# Independent turret rendering and rotation research

## Implemented

The authoritative unit state contains separate `facing` and `turret_facing`,
plus full 16-bit `body_angle` and `turret_angle` for vehicles.
For units with INI `Turret=yes`, a stationary hull keeps its heading while
the turret aims at the target. Movement updates the hull heading. Fixed guns
continue to aim with the hull. Shot events use the turret direction when present.
Slot one's client rotates both headings by 180 degrees independently.

The existing launcher's software VXL renderer now accepts optional
`turret_rotation_deg` (relative to hull) and `crop=False`. Defaults retain
the launcher's existing rendering behavior. Attached parts use their own HVA,
then local turret yaw, then the hull/world transform. Normals use the same yaw.
All parts share depth and palette/VPL. The game uses a fixed 128-pixel canvas
to preserve model origin instead of recentering differently cropped frames.
The sprite cache distinguishes both headings and owner and is bounded.
Vehicle display now samples 32 directions from the full simulation angles.
Body and turret turn using the verified Facing arithmetic at INI ROT and
TurretROT, with the latter falling back to ROT for the sentinel value 255.

`conda run -n waw2 python -m zizouqi.tools.turret_check` exports a 32-frame
real MTNK atlas at `evidence/turret-directions.png`, checks every frame has
visible pixels away from canvas edges, and checks eight distinct turret
headings with a fixed hull for both owners. Synthetic renderer tests verify
the hull pixels remain fixed while attached pixels move, and default cropping
still matches the fixed-canvas result. This is rendering evidence, not original
engine screenshot equivalence.

## Actual executable rotation evidence

The probe preserves SHA-256 and instruction bytes in
`evidence/engine/turret-check.json`.

- Unit rotation `0x736990` uses separate facing objects at unit `+0x388`
  and `+0x3A0`, taking different branches for turreted and fixed-gun units.
- Unit constructor `0x735570` reads Type `+0x71C` (ROT), calls `0x4C9680`
  for hull facing, then jumps to the turret-rate patch `0xC2D4AF`.
- That patch reads Type byte `+0x58F`; 255 falls back to Type ROT.
  `0x713732..0x71374B` reads INI `TurretROT` into that byte.
- `0x4C9680` caps signed rate at 127, takes the low byte and shifts by eight.
- `0x4C9220` sets a new desired facing, taking the current interpolated
  facing as its start and computing a shortest signed 16-bit angle difference.
  Duration is `abs(difference) / rate`, truncated to whole engine frames.
- `0x4C93D0` divides the angle difference by duration BEFORE multiplying
  by remaining frames. The checked-in YRpp header's expression multiplies
  before dividing and can produce a different result. The current executable
  therefore remains authoritative for this build.
- Unit GetFireError resolves through vtable `0x7F5C70 + 0x3C0` to `0x740FD0`.
  Its `0x741288..0x7412AA` branch selects turret or hull Current(), then
  `0x7412D4..0x7412EF` compares absolute signed 16-bit target-angle difference
  against 2048 or 4096 angle units (11.25 or 22.5 degrees). The wider tolerance
  depends on Projectile Type `+0x2DC`. `0x46BF27..0x46BF40` confirms this
  field reads INI ROT. `OmniFire`, SmallVisceroid and LargeVisceroid bypass
  the angle gate; their INI readers and offsets are also recorded.

`facing.py` ports SetROT, SetDesired and Current. Reproduce isolated emulation
with `conda run -n waw2 python -m zizouqi.tools.facing_probe`: 800 readings
including wraparound, intermediate retargets, zero/negative rates and clamping
match calls into the actual executable using synthetic memory and frame counter.

`conda run -n waw2 python -m zizouqi.tools.fire_angle_probe` compares 960
synthetic cases against the actual Unit angle-gate branch. It covers both
facing objects, tolerance boundaries, wraparound and all three bypass flags.
The direction-to-target helper return is injected; it does not validate
target-coordinate conversion or earlier GetFireError conditions.

`conda run -n waw2 python -m zizouqi.tools.turn_check` exercises real MTNK
rules and resources. ROT=5, TurretROT=5; a stationary east-facing hull remains
fixed while the turret turns north and first fires on simulation frame 12.
The 32-frame PNG/GIF and per-frame angles are saved under evidence/.
`network_check --unit mtnk` adds a real two-client tank fixture with diagonal
targets, checks intermediate turret angles and slot-one angle projection.

## Remaining

Movement/turn ordering and vehicle locomotion remain approximate: the current
simulation moves toward the target while its hull turns. Earlier GetFireError
conditions (including movement, deployment and special weapons) still require
complete reconstruction. Turret offsets,
multiturret selection, recoil, barrel pitch, HVA animation timing and SHP
direction mapping still need original-engine comparison. The renderer retains
its preexisting barrel pitch and assumes attached parts rotate about model
origin; it does not yet apply per-unit turret mounting offsets from INI.
Ruleset 8 identifies the raw angles, INI turn rates and firing-angle checks.
