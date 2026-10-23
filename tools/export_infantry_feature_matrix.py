import json
m=[
 {'feature':'gattling','status':'multistage_loader_and_unit_runtime_confirmed_infantry_dispatch_unconfirmed','evidence':['0x714016-0x714111','0x737063-0x737140','0x51BF0B','0x5200B0','InfantryClass_vtbl at 0x7EB058','TechnoClass_vtbl at 0x7F4960']},
 {'feature':'deployed_movement','status':'destination_action_chain_confirmed_locomotor_unconfirmed','evidence':['0x51AB5C','0x51AC16','0x520888']},
 {'feature':'shield','status':'infantry_damage_split_unconfirmed','evidence':['Shield/ForceShield strings only']},
 {'feature':'ammo_reload','status':'infantry_update_callsite_and_ammo_refill_observed_reload_semantics_unconfirmed','evidence':['0x51BF0B calls 0x5200B0','0x5200B0 uses this+0x6D4','this+0x2FC','type+0x684','virtual slot +0x2AC']},
 {'feature':'jumpjet_stealth_detection','status':'infantry_sensor_vtable_targets_confirmed_jumpjet_visibility_unconfirmed','evidence':['0x7142E8','0x4DE7C0','0x4DB362','0x4D7300']},
 {'feature':'multi_weapon','status':'two_candidate_selection_confirmed_active_switch_unconfirmed','evidence':['0x7415A9','type+0xE4','type+0xE8']},
 {'feature':'weapon_pickup','status':'native_lifecycle_not_found','evidence':['no verified ground-object/pickup/save chain']},
]
json.dump({'binary_sha256':'0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba','authority':'byte-checked disassembly windows; no decompiler/runtime','features':m},open('doc/gamemd_infantry_feature_matrix.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
