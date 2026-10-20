# Flat Ground Update

Current EXE SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.

`tools/ground_update_probe.py` executes `0x4675DA..0x4677D3` continuously,
including the original matrix inverse, matrix/vector products, velocity scaling
and integer position writeback. The map slope-index query is supplied as zero;
flat matrix zero is initialized by the actual `0x5AE860`, selected by startup
code at `0x75545F`. No original map lookup, bridge or object collision is claimed.

The 420 cases cover absent/present firer, strict ground-height boundary,
100-lepton penetration boundary, positive/negative/fractional velocities and
six elasticities. All match `ballistics.plane_ground_update` exactly, including
float32 truncation rather than nearest rounding. Instruction bytes, original
inputs, actual outputs and map-query counts are retained in
`evidence/engine/ground-update-probe.json`.

## Owner Branch

The nonvertical update at `0x467417..0x467425` puts Bullet+0xB0 (firer) into
stack+0x64. Ground handling at `0x467609..0x46760F` tests this value.

With no bridge flags and a nonnull firer, `0x46777A..0x46778A` skips the ground
clamp/matrix path and does not set its contact flag. This remains true below
ground. Position and velocity are not clamped or reflected by this branch.
Earlier object/map checks and later low-speed checks can still affect flight;
this result must not be generalized into "owned bullets never hit terrain".

With a null firer and a floating candidate below ground, the previously verified
100-lepton clamp applies. The matrix path converts velocity to float32, converts
Elasticity to float32, multiplies and stores float32 results, reverses local Z,
and transforms back. On the flat identity matrix this becomes elasticity
scaling of X/Y and sign reversal of scaled Z. The branch sets contact and
detonation-selection locals before integer position writeback.

Projectile constructor `0x46BC65..0x46BCA4` initializes Type+0x2C8 to double
0.75. The read at `0x46BF5B` uses string `Elasticity` at `0x8184F4` and stores
the resulting double. Runtime descriptors now preserve it.

## Runtime Correction

Ruleset 15 replaces ruleset 14's unconditional ownerless flat-ground assumption.
`ArcingFlight` retains explicit `has_owner` state; normal battle launches have
a firer. Tests exercise both branches, actual position/velocity and contact
selection. This corrects one component of the flight model, not the full
Bullet AI map/bridge/object/low-speed/bounce state machine.

Reproduce:

```powershell
conda run -n waw2 python -m zizouqi.tools.ground_update_probe
```
