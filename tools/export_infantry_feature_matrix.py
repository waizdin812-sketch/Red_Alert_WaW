import json
m=[
 {'feature':'gattling','status':'runtime_chain_confirmed_infantry_use_unconfirmed','evidence':['0x71401D','0x737069','0x7370B8','0x70DE70','0x70E000','0x70DDF0']},
 {'feature':'deployed_movement','status':'destination_action_chain_confirmed_locomotor_unconfirmed','evidence':['0x51AB5C','0x51AC16','0x520888']},
 {'feature':'shield','status':'infantry_damage_split_unconfirmed','evidence':['Shield/ForceShield strings only']},
 {'feature':'ammo_reload','status':'generic_runtime_chain_confirmed_infantry_callsite_unconfirmed','evidence':['0x714754','0x71476D','0x71334A','this+0x2FC']},
 {'feature':'jumpjet_stealth_detection','status':'sensor_radius_chain_confirmed_infantry_visibility_unconfirmed','evidence':['0x7142E8','0x4DE7C0','0x4DB362','0x4D7300']},
 {'feature':'multi_weapon','status':'two_candidate_selection_confirmed_active_switch_unconfirmed','evidence':['0x7415A9','type+0xE4','type+0xE8']},
 {'feature':'weapon_pickup','status':'native_lifecycle_not_found','evidence':['no verified ground-object/pickup/save chain']},
]
json.dump({'binary_sha256':'0dfbfdcb8404f5c43f8689c600f6231adf133399b7d7601d37dda26405a5edba','authority':'byte-checked disassembly windows; no decompiler/runtime','features':m},open('doc/gamemd_infantry_feature_matrix.json','w',encoding='utf-8'),ensure_ascii=False,indent=2)
