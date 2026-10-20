# Projectile Launch Angle

Target executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.

Reproduce with `conda run -n waw2 python -m zizouqi.tools.launch_angle_probe`.
Inputs, output doubles, table hashes and instruction bytes are retained in
`evidence/engine/launch-angle-probe.json`. Probes execute actual PE instructions
in synthetic x86 memory with FPCW=0xE7F. They do not launch or modify gamemd.exe.

## Verified Chain

- FireAt calls the pitch wrapper at `0x6FED21`.
- Inner solver `0x48A9D0` receives speed in EDX, Lobber in CL, horizontal
  distance, target-minus-source height, gravity and output pointer on the stack.
- Positive height takes an early fixed-angle branch, regardless of Lobber.
- Otherwise the discriminant is `speed^4 - 2*speed^2*height*gravity - gravity^2*distance^2`.
  The selected squared horizontal speed is
  `(speed^2-height*gravity +/- approximate_sqrt(discriminant)) / (2*(1+height^2/distance^2))`.
  Ordinary uses plus; Lobber uses minus. Negative discriminants have no solution.
- The result passes through approximate square root and acos lookup
  `0x4CADB0`, rather than Python's acos. The full 4097-float asin table at
  `0x859094` matches float32-toward-zero conversion of `asin(i/2048-1)`.
- Wrapper `0x48A8D0` repeats the ordinary solve at distance+1 to choose pitch
  sign, then converts radians into a 16-bit direction.
- The FireAt block `0x6FEF6E..0x6FF000` converts the pitch back into radians,
  calls sine/cosine lookup, scales horizontal velocity and writes vertical velocity.
  The full 10240-float sine table at `0x84F084` is reconstructed, including
  original x87 residuals at pi and 2*pi. Signed indexing and odd-index rounding
  follow the actual lookup functions at `0x4CACB0` and `0x4CAD00`.

864 inner calls match exactly. 862 wrapper calls match exactly; the remaining
two fixtures exercise the undefined case below. 646 successful pitch results
also match all three doubles from the actual FireAt velocity block, using
explicit horizontal components and magnitude. Table entries are checked individually.

## Undefined Wrapper Case

The wrapper ignores the second solver's return flag. If the distance solve
succeeds but distance+1 fails, it compares an unwritten stack local with the
first angle. The probe records those two fixtures separately. `launch_pitch`
returns None for them; it does not claim to reproduce process-history-dependent
stack contents. Zero speed/distance are also outside the verified input grid.

## Integration Boundary

`ballistic_step` now also reproduces the nonvertical Bullet AI block
`0x46718F..0x467494`, before collision and map checks. Gravity is subtracted
from vertical velocity before movement. Position starts from integer coordinates,
adds the updated velocity, then truncates each coordinate toward zero into integer
leptons. Fractional positions do not accumulate across frames. 1500 steps, in
10-frame sequences covering Floater and positive/negative positions and velocities,
match actual instructions. Evidence: `evidence/engine/ballistic-step-probe.json`;
reproduce with `conda run -n waw2 python -m zizouqi.tools.ballistic_step_probe`.
`Vertical` is read from literal `0x81B00C` at `0x46C351`, with its result
stored in Type+0x2C0 at `0x46C36D`; the probe sets this byte to zero. This does
not verify vertical acceleration, steering, map/bridge/collision checks or fuse.

The probe now also executes `0x4677A8..0x4677D3` to verify the integer location
used by later checks, and `0x467A6A..0x467B1A` to verify the updated velocity
is copied back to Bullet+0xE8. Intervening collision/map checks are skipped;
all 1500 fixture steps check both writes, not just the temporary arithmetic.

These helpers are not yet used by the battle scheduler. Existing flight still
uses launch-time target positions and a fixed visual arc. Initial horizontal
normalization, FLH, source/target heights, collision, fuse, per-frame position
rounding and velocity updates must be connected and checked before replacing it.
The velocity block checks provide its horizontal inputs explicitly; they do not
establish full FireAt equivalence. Phobos source comments helped locate functions
but its approximate speed multipliers were not adopted as executable behavior.

REA `function gamemd.exe 0x48A9D0 --format json` was attempted on 2026-10-18;
it reports provider_unavailable: Ghidra and IDA are not configured, and Hopper
does not support this host. These results are direct disassembly/emulation,
not a claim that REA's deep decompiler is operational.
