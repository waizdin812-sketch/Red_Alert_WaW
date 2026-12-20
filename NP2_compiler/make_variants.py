from pathlib import Path
from NP2_compiler.compiler import export_game, PATCH_DETAILS
base=Path('NP2_compiler/base/gamemd.exe')
alln=[n for n in PATCH_DETAILS if n!='animation_repair']
for label, remove in [('all_no_bld',{'building_unit_change'}),('all_no_mobile',{'infantry_mobile_deploy'}),('all_no_eq',{'equivalent_prerequisites'}),('all_no_powers',{'powers_up_multiple'}),('all_no_cameo',{'cameo_change','only_show_cameo'}),('all_no_ai',{'ai_trigger_modify','ai_traffic_jam'})]:
    out=Path('NP2_compiler/test/game')/(label+'.exe')
    try:
      export_game(base,out,'5902',[n for n in alln if n not in remove])
      print(label,out.stat().st_size)
    except Exception as e: print(label,'ERR',e)
