# Projectile Initialization And Empty Ground Contact

Executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.
All comparisons execute original PE instructions in Unicorn with synthetic
objects and stack inputs. They are branch emulations, not live-game captures.

## Initial Speed And Heading

`0x6FE98A..0x6FEABF` caps initial speed at half the truncated approximate
3D source-to-target distance. Positive ROT or Vertical overrides it to 1
when the firer's RadialFireSegments is zero, and stores configured weapon
speed separately at Bullet+0x110. The initial vector is scaled from (100,0,0)
using the engine's floating-point arithmetic. Zero speed is not universally
replaced by a positive speed in this block.

`0x4CAE30` uses float32 input coordinates and an accumulated float32 atan
table. All 4097 entries match. The out-of-table and vertical-axis constant
is the stored float32 value 1.5707963705062866 at 0x7E897C; recomputing pi/2
under the runtime's truncation mode gives a different result.

`0x6FE902` quantizes this angle into a 16-bit heading.
`0x6FEBEB..0x6FEC8F` rotates the horizontal velocity using the sine table;
its zero-vector fallback has magnitude 100. Caller gates, FLH and subsequent
pitch selection are outside these fixtures.

Reproduce with `conda run -n waw2 python -m zizouqi.tools.initial_velocity_probe`
and `conda run -n waw2 python -m zizouqi.tools.heading_velocity_probe`.
There are 360 initial-vector cases, 49 atan2 cases, 49 heading cases and
196 horizontal-vector cases. Inputs, outputs and instruction bytes are in
`evidence/engine/initial-velocity-probe.json` and `heading-velocity-probe.json`.

## Ground Contact

`0x4675DA..0x467666` checks floating candidate Z before integer position
writeback. With bridge flags clear, no collision object and no owner object,
Z strictly below terrain height contacts ground. Penetration strictly less
than 100 leptons is clamped to the terrain; deeper penetration is preserved.
For example, Z=-0.1 contacts ground at height 0 even though integer Z is 0.

Reproduce with `conda run -n waw2 python -m zizouqi.tools.ground_contact_probe`.
524 cases match; evidence is `evidence/engine/ground-contact-probe.json`.
Terrain height is supplied. Reflection, bridges, object collision and later
detonation gates remain outside the verified scope.

## Connected Ordinary Arcing Launch

The `arcing_launch_velocity` helper connects the preceding initial-speed and
heading calculations with pitch selection and the final velocity block.
The initial distance cap writes back to the integer speed at stack+0x28.
The arcing pitch call at `0x6FED21` uses this capped integer, not the original
weapon speed or the slightly smaller floating vector scale. For example,
speed 20 at delta (1,0,0) is capped to 0 and fails the pitch solver, even though
the standalone solver with speed 20 succeeds. Do not invent a valid shot when
the original launch reports failure.

After horizontal rotation, `0x6FEEB5..0x6FEF6E` measures horizontal and 3D
vector lengths again. Its vertical-angle calculation for the zero-Z ordinary
initial vector gives the neutral quantized angle 16383, so no horizontal
normalization division is selected. Final pitch uses the approximate magnitude
of the rotated vector, retaining lookup and floating arithmetic effects.

`tools/arcing_launch_probe.py` executes the connected blocks from `0x6FE902`
to `0x6FF000`, skipping radial adjustments and injecting the Lobber selector
return at `0x70D590`. 224 cases compare the capped integer speed, success flag
and final three-axis velocity, covering multiple quadrants, positive/negative
height differences, Floater, Lobber and failed launches. Inputs, output vectors,
original instruction bytes and skipped/injected scope are saved in
`evidence/engine/arcing-launch-probe.json`. The fixture does not execute FLH,
scatter, the Lobber selector's internal conditions or Bullet::MoveTo.

Reproduce: `conda run -n waw2 python -m zizouqi.tools.arcing_launch_probe`.

## Integration Status

These helpers are not yet connected to the battle scheduler. The battle still
uses scheduled impacts and simplified visual arcs. Full flight integration
requires verified launch coordinates, steering and collision/detonation gates;
these results do not establish complete projectile or SHP/VXL equivalence.
