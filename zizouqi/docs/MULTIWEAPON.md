# Multiple-Turret Weapon Slots

Ruleset 18 compiles numbered normal and elite weapons for TurretCount>0,
in addition to the existing gattling path. Ordinary multiple-turret units carry
their current zero-based weapon index through catalog, deployment and battle
selection. Empty IFV starts at index zero and selects Weapon1/Weapon1FLH;
its Primary field does not replace the numbered slot's muzzle coordinates.
Card weapon statistics use the selected initial slot as well.

The real FV ART section supplies Weapon1FLH=64,48,180 and has no
PrimaryFireFLH. The previous compiler retained Primary and ElitePrimary only,
causing the muzzle Z to become zero and leaving the IFV on provisional flight.
The actual game purchase/deploy/start path now launches a HomingFlight from
the numbered slot's FLH. The other numbered weapons are preserved but are not
automatically chosen based on armor: those represent passenger modes.

## Executable Evidence

The Unit constructor stores vtable 0x7F5C70 at 0x73543A. Its SelectWeapon
entry +0x2E4 points to 0x746CD0, and GetWeapon +0x3F8 points to 0x70E140.
SelectWeapon delegates to 0x6F3330 outside the deployed-weapon override.
When Type+0x808 (TurretCount) is positive and Type+0xCD5 (IsGattling) is
false, 0x6F3360 returns CurrentWeaponNumber (+0x138), replacing only -1 with
zero. This branch precedes target-specific primary/secondary selection.

GetWeapon queries elite state at 0x750010. The elite array accessor 0x7177E0
returns Type+0xA94+index*28. If its weapon pointer is null, GetWeapon falls
back to the normal accessor 0x7177C0, Type+0x898+index*28. Thus fallback is
per slot, even when another elite slot exists. The FLH occupies struct+4.
GetFLH 0x6F3AD0 calls this actual GetWeapon through virtual +0x3F8.

At 0x735678, a Gunner unit's constructor calls 0x70DC70 with argument zero.
That function writes the weapon index and obtains the corresponding turret
mapping. The full passenger add/remove and turret-mode transition logic is
not ported by this change; the autochess transport UI remains unfinished.

`tools/multiweapon_probe.py` executes 20 slot-selection cases, 72 normal/elite
lookups and 576 connected GetFLH calls, covering all 18 slots, eight headings,
elite presence/absence and stack cleanup. Type, elite classification, heading
and render-coordinate callbacks are explicit fixtures; the weapon accessors
and FLH arithmetic execute original instructions. Evidence is retained in
`evidence/engine/multiweapon-probe.json` with the executable hash.

`test_multiweapon.py` also checks real FV compiled data, elite per-slot fallback
and the normal purchase/deploy/combat path. `homing_check --unit fv` renders
47 real-resource flight frames with a moving target and 12 impact damage,
recorded in `evidence/homing-fv-path.gif` and `engine/homing-fv-check.json`.
These checks do not establish full original-game combat or passenger behavior.

Full regression: 115 passed in 193.40s; subsequent selected multiweapon/game
tests after the card-stat update: 12 passed in 3.55s. Two real Qt IFV clients
passed purchase, private deployment, reconnect, numbered-slot guided snapshots,
combat and next-round library/economy. Ruleset 18 server data was exported and
the PyInstaller build passed.

## Ordinary Gunner Transition Research

The Unit vtable's +0x4D4/+0x4D8 entries are ReceiveGunner 0x746420 and
RemoveGunner 0x7464E0. With no timed bomb attached, ReceiveGunner reads the
passenger type's IFVMode at +0x688 and calls 0x70DC70. RemoveGunner calls
that helper with zero, including when its passenger argument is null.
The IFVMode INI read stores this field at 0x714794.

The helper leaves both state fields unchanged when IsChargeTurret (+0x810)
is set. Otherwise modes 0..17 select that zero-based weapon index; all other
values select zero. It reads Type+0x814+mode*4 via 0x7178B0 to set the current
turret independently of the weapon index. `gunner_weapon_state` ports this
behavior. `gunner_probe` executes both complete transition functions with the
timed-bomb pointer absent, plus the actual mapping helpers, across 396 cases.
Inputs cover every valid mode, negative/out-of-range values, charge turrets,
existing states and null/non-null removal. Type queries are fixture callbacks.

Turret mapping is not an identity assumption: the original INI block reads
NormalTurretIndex then NormalTurretWeapon, and calls 0x717890 to store the
index at Type+0x814+weapon*4. The subsequent mode names have their own pairs.
This field relationship was inspected statically; the complete mapping read
chain and WAW extra-mode patches still require execution checks before runtime
transport integration. Timed-bomb ownership, passenger lists, boarding UI,
network commands and rendered turret replacement remain unfinished.
