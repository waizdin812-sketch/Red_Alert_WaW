# Same-object infantry deployment conversion

Patch name: infantry_mobile_deploy. Target: NPSE 2.0 #359.

Deployment changes the existing InfantryClass type, preserving address, ID,
owner and experience. Health is scaled by maximum health. Weapons, FLH and
walking/firing sequences come from the current type. No death/spawn is used.

Configure each source infantry with Deployer=yes and
MobileDeploy.TransformTo=TargetInfantryID. Targets must be registered in
InfantryTypes. Reciprocal pairs and cycles are supported. Without TransformTo,
native deployment behavior remains. Buildability is not changed automatically.
Two types sharing artwork can expose different weapons through deployment.

Hooks cover type construction, INI loading and infantry deployment. AI update
hooks are preserved. The installer verifies signatures and supports removal.
Current form uses native serialization. Enable via user_config.json patch_list.
This is included in the default patch list. Configuration migration revision 2
adds it once to older configurations and preserves subsequent explicit opt-outs.

Run Python through conda run --no-capture-output -n waw2 python.
Tests: tests/test_infantry_mobile_deploy.py covers installer and launcher wiring.
tools/validate_infantry_mobile_deploy.py --type-switch tests reciprocal E1/SHK
movement, walking/firing sequences, weapons, FLH, damage and object identity.
Add --reload to check save/reload. The isolated fixture needs reciprocal rules.

Evidence: .temp/infantry-deploy/cycle-runtime.json records the seven-type cycle;
type-switch-runtime.json records movement/combat; type-switch-reload-runtime.json
records save/reload. Reports monitor new except.txt and observe five seconds
after results. These runs passed without a new IE.

Mixed special abilities/locomotors, multiplayer synchronization and repeated
wounded conversion have not been exhaustively validated.
