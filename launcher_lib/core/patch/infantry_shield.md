# Infantry Shield (prototype)

Patch ID: `infantry_Shield`. Supported target: NPSE 359.

The prototype is registered with the launcher patch dispatcher, but is not
enabled by default while integration and visual validation remain unfinished.
Do not enable it in a normal game yet: its animation resources currently
require staging into the isolated fixture.

## Per-infantry INI settings

```ini
[E1]
InfantryShield.Enabled=1
InfantryShield.TriggerPercent=40
InfantryShield.Capacity=100
```

Defaults are enabled, 40 percent health, and 100 damage points. Use 30 for a
30 percent threshold, or Enabled=0 to exclude a type. The shield activates
once per unit lifetime after its surviving health reaches the threshold.
It has no expiration timer or passive regeneration. Shield overflow continues
through native health/death handling. Healing does not refill it.

## Current implementation and evidence

- C source: `infantry_shield.c`, independent arithmetic: `infantry_shield_core.h`.
- Payload builder: `tools/build_infantry_shield.py`.
- SHP builder: `tools/build_infantry_shield_assets.py`; generated 16-frame
  48x64 indexed `WAWSHLD.shp`, art configuration uses Translucency=50.
- Isolated fixture runtime report: `.temp/infantry-shield/combat-runtime.json`.
- Observed: E1 max health 125; health 51 to 50 activates a 100-point shield;
  30 damage leaves health 50; another 90 damage leaves health 30; the animation
  disappears after break and stays absent for 300 frames. No new except.txt
  appeared, including the five-second post-result observation.

These checks execute the game with controlled native damage calls. They do
not yet establish projectile combat coverage, visual quality, save/load
persistence, multiplayer synchronization, transport/cloak behavior, or safe
reuse across consecutive scenarios. State is currently held in a process-local
table; save/load persistence must be implemented before normal deployment.
The last runtime report predates the type-configuration cache optimization;
rebuild and rerun before claiming the current payload is verified.
