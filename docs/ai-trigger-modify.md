# ai_trigger_modify

One optional `patch_list` entry implements wounded withdrawal with friendly
cover, team regrouping during long marches, interception of armed defenses
along the pursuit corridor, and attack range control with bounded retreat.
It preserves the original pursuit target and reevaluates obstacles before
resuming movement. AI production and all MIX/INI data are unchanged.

The native controller currently covers computer-owned tanks (non-naval Recon,
AFV, IFV and LRFS vehicles) and infantry in skirmish mode. Human orders,
ships, noncombat/support vehicles, aircraft, buildings and multiplayer
are excluded. Retreat depends on traversable local terrain; this does not
guarantee zero damage, perfect formations or successful disengagement.
Formation waits apply to native teams with at least ten eligible members.
Wound withdrawal requires nearby healthy allies and does not restore HP.

Defaults include `ai_trigger_modify`. Existing explicit lists remain explicit:
add that name to enable; removing it from the list disables the verified hooks
on the next patch-manager run. The unused payload section remains available
for safe re-enabling. Other patches and INI settings are preserved.

Source: `launcher_lib/core/patch/ai_trigger_modify.c`. Regenerate its embedded
Python payload using `conda run -n waw2 python tools/build_ai_trigger_modify.py`.
Users need no compiler, pefile, external DLL or experiment folder at runtime.
The installer validates the executable identity, hook signatures, payload
bytes and both hooks. Conflicting experimental `.aicover` images are rejected.

Runtime evidence: `.temp/ai-path-audit/target-runtime.json`. The packaged patch
destroyed two powered Prism Towers, resumed pursuit and destroyed the IFV,
with all four Prism Tanks remaining at full HP. This fixture is not exhaustive
coverage for every unit, map, saved game or battle. Controller state is not
serialized; saved-game behavior remains experimental.
