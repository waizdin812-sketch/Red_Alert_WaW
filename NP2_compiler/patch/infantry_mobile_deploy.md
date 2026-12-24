# Same-object infantry deployment conversion

Patch name: infantry_mobile_deploy. Target: NPSE 2.0 #359.

Deployment changes the existing InfantryClass type, preserving address, ID,
owner and experience. Health is scaled by maximum health. Weapons, FLH and
walking/firing sequences come from the current type. No death/spawn is used.

Add the custom key to the source infantry's section in `rulesmd.ini`. For
example, this makes a deployed GI switch to a Tesla Trooper, and the next
deployment switch it back:

```ini
[E1]
Deployer=yes
InfantryDeployTo=SHK

[SHK]
Deployer=yes
InfantryDeployTo=E1
```

The target ID must be in `InfantryTypes`. Repeat `InfantryDeployTo` on each source type
to make a longer cycle. In some country rulesets the US infantry is `AE1`,
not `E1`; configure the ID actually used by that side. The patch does not
change buildability or add target types. Without TransformTo, native deploy
behavior remains. Two types sharing artwork can expose different weapons.

Put the rules in the game's active rules source (normally `expandmd99.mix`),
and select `infantry_mobile_deploy` in NP2Compiler before exporting the game.

Hooks cover type construction, INI loading and infantry deployment. AI update
hooks are preserved. The installer verifies signatures and supports removal.
The patch uses native serialization.

Run Python through conda run --no-capture-output -n waw2 python.
Tests: tests/test_infantry_mobile_deploy.py covers the installer and compiler integration.
launcher_lib/tools/validate_infantry_mobile_deploy.py --type-switch tests reciprocal E1/SHK
movement, walking/firing sequences, weapons, FLH, damage and object identity.
Add --reload to check save/reload. The isolated fixture needs reciprocal rules.

Evidence: .temp/infantry-deploy/cycle-runtime.json records the seven-type cycle;
type-switch-runtime.json records movement/combat; type-switch-reload-runtime.json
records save/reload. Reports monitor new except.txt and observe five seconds
after results. These runs passed without a new IE.

Mixed special abilities/locomotors, multiplayer synchronization and repeated
wounded conversion have not been exhaustively validated.
