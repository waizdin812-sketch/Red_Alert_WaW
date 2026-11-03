import hashlib
import json
from pathlib import Path
m=[
 {'feature':'gattling','status':'loader_and_stage_weapon_selection_confirmed_natural_progression_unconfirmed',
  'evidence':['InfantryType +0x64 -> 0x5240A0 -> 0x712170 loader',
              'Infantry +0x2E4 -> 0x5218E0 -> 0x6F3330 -> stage indices',
              '0x70DE70 / 0x70E000 with actual Infantry vtable: 25 synthetic cases',
              'doc/gamemd_infantry_gatling_followup_20261029.md'],
  'remaining':['recursive and indirect natural progression scheduling',
               'type+0xA90 extension object initialization',
               'nonzero index uses Secondary animation; DeployFire bypass',
               'gameplay/save/network validation']},
 {'feature':'deployed_movement','status':'two_command_gates_and_animation_state_loss_confirmed_retained_deployment_unimplemented',
  'evidence':['0x51AA40 and 0x51D0D0 conditional deployment command gates',
              '0x4D94B0 -> Walk Move_To 0x75ACB0 accepts synthetic deployed state',
              '0x520AE0 moving branch forces sequence 3/6 and deployment predicate becomes false',
              'DeployedCrushable-related +0x2A4 can remain set when sequence is forced to walking',
              'doc/gamemd_infantry_movement_followup_20261029.md'],
  'correction':'instance+0x6DB is crawling/prone-related, not deployment; +0x674 is locomotor interface',
  'remaining':['preserve deployment mode during locomotion and firing',
               'occupation/collision and exit-state cleanup', 'gameplay/save/network validation']},
 {'feature':'shield','status':'infantry_damage_split_unconfirmed','evidence':['Shield/ForceShield strings only']},
 {'feature':'ammo_reload','status':'initialization_decrement_empty_gate_helpers_and_raw_stream_confirmed_normal_tick_scheduling_unconfirmed',
  'evidence':['0x517CC0: InitialAmmo=-1 falls back to Ammo capacity',
              'Infantry +0x390 -> 0x70D670 decrement; 0x6FCA0D empty-ammo gate',
              'Fraidycat/Fearless conditional refill is distinct from generic Reload',
              'Infantry +0x424 -> 0x6FB010; 0x6FB080 timer helper',
              'DamageReducesReadiness path 0x701B62 calls timer helper',
              '0x410320 / 0x410380 raw 0x6F0-byte object stream includes existing ammo/timer fields',
              'doc/gamemd_infantry_reload_followup_20261029.md'],
  'remaining':['recursive and indirect normal tick scheduling',
               'ManualReload policy and initial-empty/shot/damage timer interaction',
               'full outer load reconstruction, actual saves and multiplayer regression']},
 {'feature':'jumpjet_stealth_detection','status':'sensor_count_consumers_confirmed_flight_cell_migration_gap_in_selected_path',
  'evidence':['Infantry +0x4E8/+0x4EC -> 0x4DE7B0/0x4DE940',
              'Cell sensor counters -> visibility 0x703860 and firing 0x6FC26F',
              'Jumpjet state 3 -> 0x54BFF0 -> 0x4138C0 updates air tracker, selected prefix does not migrate sensor counters',
              'doc/gamemd_flight_sensors_followup_20261029.md'],
  'remaining':['all compensation paths and concrete locomotor visibility override',
               'balanced add/remove through landing/crash/death/load/owner change',
               'gameplay/save/network validation']},
 {'feature':'multi_weapon','status':'infantry_selection_slots_observed_active_multislot_switch_unconfirmed','evidence':['Infantry slot +0x2E4 -> 0x5218E0','Infantry +0x3F8 -> 0x70E140','0x5206B0 selects primary/secondary firing frames','0x7415A9 is a Unit reference, not an Infantry dispatch proof'],'remaining':['complete Infantry selection','more than two player-selected slots','HUD/input/network']},
 {'feature':'weapon_pickup','status':'native_lifecycle_unconfirmed_in_audited_paths','evidence':['no verified ground-object/pickup/save chain in current evidence; not an exhaustive absence claim']},
]

def main():
    digest = hashlib.sha256(Path('gamemd.exe').read_bytes()).hexdigest()
    if digest != '0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba':
        raise ValueError('Current binary differs from the reviewed sample')
    result = {'binary_sha256':digest, 'review_date':'2026-10-29', 'goal_status':'active',
              'game_runtime_validated':False, 'feature_patches_written':False,
              'authority':'current-PE bytes, Ghidra observations and scoped synthetic CPU emulation',
              'report':'doc/gamemd_infantry_findings_20261029.md',
              'limitations':['Current EXE includes extension sections; no clean-original attribution.',
                             'Synthetic CPU tests do not establish gameplay, save or multiplayer behavior.',
                             'Coverage differs by feature; no all-infantry completeness claim.'],
              'features':m}
    target = Path('doc/gamemd_infantry_feature_matrix.json')
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'output':str(target),'features':len(m),'goal_status':'active'}))

if __name__ == '__main__':
    main()
