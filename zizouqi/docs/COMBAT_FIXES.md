# AGTNK, Audio And Occupation

Ruleset 16 fixes the American grizzly's missing numbered weapons. The local
`rulesmd.ini` defines AGTNK as IsGattling/IsCyclicGattling, with Weapon1/2
GrizzlyNoWeapon, Weapon3/4 GrizzlyMissile (Burst=4, Damage=30), and Weapon5/6
A105mm (Damage=75). Stage thresholds are 5, 40, 400, RateUp=1, RateDown=10.
These fields and numbered normal/elite weapons and FLH are compiled from INI,
not hard-coded for the grizzly. Existing armor/damage and arcing flight paths
apply to the resulting shots.

The old compiler only retained Primary/Secondary and elite counterparts, so
AGTNK fired its invisible placeholder forever. The renderer drew a fallback
line for every immediate shot, which made this look like a laser. Immediate
lines now require a configured beam; invisible effects without an animation
do not get a fallback explosion ring.

## Executable Evidence

`tools/gattling_probe.py` executes complete original functions 0x70DE70 and
0x70E000, including the current executable's cyclic patch at 0xC31A00.
Type, weapon, normal veterancy and audio callbacks are explicit fixtures.
360 combinations verify stage boundaries, rise/decay, zero and multiframe
arguments, cyclic/noncyclic configurations and every stage. The rise path
compares the old counter for stage advancement, not the newly incremented
counter. A cyclic counter already at its last threshold resets on the next
rise call. Evidence retains inputs, outputs and EXE hash in
`evidence/engine/gattling-probe.json`.

The battle currently advances this state while a live target is in weapon
range, otherwise decays it. Full original firing-error eligibility, aircraft
weapon-pair selection, veterancy and audio stage loops remain incomplete;
the component evidence does not prove those caller behaviors equivalent.

## Audio

`audio.py` reuses `launcher_lib.utils.tech_tree_audio.GameAudioLibrary` for
MIX/audio.idx/audio.bag lookup and WAV decoding, then uses bounded QSoundEffect
voice pools and temporary WAV files. Weapon Report, muzzle/explosion animation
Report, unit MoveSound and DieSound are played locally from authoritative
battle events. The audio device can be muted using the speaker button.

AGTNK's weapon Report fields are empty. Its art animations AGTNKFIRE2 and
AGTNKFIRE provide SLFVHoverAttack and GrizzlyTankAttack respectively, so
reading weapon Report alone would still leave it silent. These references
are resolved from artmd.ini and soundmd.ini. Full sound priority, spatial
attenuation, pitch variation, looping and the original sound RNG are not ported.

## Occupation

The flat 24x16 autochess arena now reserves a whole cell when either occupant
is a vehicle. Living vehicles cannot share a cell or pass through another
unit. Swept movement also preserves a minimum 0.8-cell center separation.
Moves are accepted deterministically against current occupation, and blocked
units use an eight-neighbor route with diagonal corner checks and retained
waypoints. Dead units release occupation. This is an autochess movement rule,
not a port of the original locomotor, bridges, terrain or projectile collision.

## Verification

- Full tests: 97 passed in 208.85s.
- Real AGTNK battle: four rocket shots precede cannon shots and the cycle repeats.
- Three occupation checks: deployment rejection, stationary-blocker detour,
  and six opposing moving tanks retain unique cells and minimum separation.
- `tools/american_grizzly_check.py`: real VXL/SHP rendering, original sound
  bank decoding, Qt Ready/playing states and mute passed. Acoustic output was
  not measured. Screenshots and audio metadata: `evidence/agtnk-*`.
- `tools/network_check.py --unit agtnk`: two real Qt clients verified purchase,
  private deployment, reconnect, synchronized rocket/cannon attacks, audio
  pool creation, results and next-round library/economy.
- Server catalog exported for ruleset 16; PyInstaller build and packaged
  launch screenshot passed. The package includes the Qt Windows audio plugins.
