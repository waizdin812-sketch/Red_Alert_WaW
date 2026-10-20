# Projectile Contact And Target Snap

Initial velocity, horizontal heading and floating-point empty-ground contact
are now separately verified; see `PROJECTILE_INITIALIZATION.md` for evidence
and the remaining integration limits.

Executable SHA-256:
`0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba`.
These are actual PE branch emulations with explicit synthetic inputs. Original
instruction bytes, all fixtures and results are retained in the JSON files below.
No executable files or live game processes are modified.

## First Target-Cell Detonation Branch

`0x4677D3..0x467890` converts the current projectile and stored target X/Y
coordinates into cell coordinates, compares them, rejects Vertical projectiles,
and calls the projectile's virtual height query. Height strictly below twice
the value at global `0x89DE70` takes the detonation path.

Cell conversion truncates signed integers toward zero when dividing by 256,
then keeps 16 bits. Python floor division is not equivalent for negative inputs.
The fixture supplies both the height-query return value and the level-height
global. It does not establish terrain-relative height calculation or prior
control-flow eligibility. Startup value 104 is now separately verified below.

The branch sets the detonation integer at stack+0x20, the flag at stack+0x18
and target-cell flag at stack+0x1F before branching to `0x467B7A`.

Reproduce: `conda run -n waw2 python -m zizouqi.tools.target_contact_probe`.
2592 cases match, including negative cell boundaries, Vertical, and strict height
boundaries. Evidence: `evidence/engine/target-contact-probe.json`.

## Target Snap Before Detonation

`0x467CCA..0x467E53`, when selected by its caller, rejects Airburst and
Proximity. It gets the target coordinates through virtual slot+0x58.
The distance vector is `(projectile.x-target.x, projectile.y-target.y,
trunc((projectile.z+target.z)/2)-target.z)`. Its magnitude uses the engine
approximate square root, then truncates to integer leptons. A target-cell
contact flag divides this integer distance by 3, again truncating.

An Arm helper result of 1 bypasses the distance test. Otherwise snapping is
allowed when this distance is at most `max(128, 2*approximate_magnitude(velocity))`.
The successful branch at `0x467E37` queries the target through virtual slot+0x48
and calls the projectile's location setter at slot+0x1B4. Thus the engine can
move the explosion to the target's current location, but this is conditional.

The fixture injects the +0x58 target coordinates, velocity, caller-selected
Arm state and contact flag. It validates only the decision to enter the setter
branch. Target virtual-method implementations, Arm timing, caller gates and
the location setter are not established by this probe.

Reproduce: `conda run -n waw2 python -m zizouqi.tools.target_snap_probe`.
2592 cases match, including distance/speed boundaries, height differences,
Airburst, Proximity, contact flag and Arm-state bypass.
Evidence: `evidence/engine/target-snap-probe.json`.

Approximate square root affects the integer boundary: horizontal distance 129
produces integer distance 128 and can snap with the minimum threshold. At speed
100, horizontal distance 201 likewise produces 200. Tests include both sides
of these observed boundaries; exact Euclidean distance would change behavior.

## Runtime Status

Update: ruleset 14 now composes these helpers for ordinary flat-arena arcing
shots. See `ARCING_RUNTIME.md` for integration evidence and remaining limits.
The following paragraph records the earlier pre-integration state.

Arm initialization and state checks have since been ported and verified;
see `PROJECTILE_FUSE.md`. This removes the unknown Arm-helper calculation
from the research list, but its full Bullet AI integration remains pending.

The predicates are implemented in `ballistics.py` but are not yet connected to
the battle scheduler. The scheduler still schedules impact by time and retains
the original target reference. Full collision integration must also reconstruct
source/target heights, ground impact, terrain/building and bridge collision,
initial velocity normalization, Arm eligibility and location writeback.
Applying only the first contact rule would leave some missed-target projectiles
without a valid end-of-flight path. These branch checks are not full projectile
or original-game combat equivalence.

## Startup Level Height

`tools/world_constants_probe.py` executes the seven initializer pointers stored
at `0x8127F4..0x81280C`, in their original table order, including the original
CRT math and trigonometric lookup functions. Both initial FPCW=0x27F and
FPCW=0xE7F produce integer 104 at `0x89DE70`.

The chain establishes approximate cell diagonal 362.0386657714844 at
`0x89DDF8`, angle 60 degrees in radians at `0x89DE00` and angle 90 degrees
in radians at `0x89DDD8`. `0x4661A0` evaluates the tangent lookup of their
difference, multiplies by the diagonal and 0.5, then converts to integer.
The constant `ENGINE_LEVEL_HEIGHT=104` supplies the default for the ported
target-cell predicate; fixture callers can still explicitly supply other values.

Evidence `evidence/engine/world-constants-probe.json` preserves initializer
bytes, pointer references, table address, intermediate globals and results.
Reproduce: `conda run -n waw2 python -m zizouqi.tools.world_constants_probe`.
This executes the selected startup table slice, not the full game startup;
later runtime mutation and actual terrain-relative height queries are outside
this probe's scope.
