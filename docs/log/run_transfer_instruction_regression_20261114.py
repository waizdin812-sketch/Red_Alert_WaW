from pathlib import Path
import json
from tools import record_re_flight as recorder
from tools.re_production_probe import production_configuration
from tools.test_re_probe_pair import run
original=recorder.capture_configuration
def experimental(exe,*args,**kwargs):
 config=original(exe,*args,**kwargs)
 detail=production_configuration(exe,queue_transfers=True)
 config.update({k:detail[k] for k in ('inputQueueTransfers','inputQueueTransferStatus')})
 addresses={s['va'] for s in config['sites']}
 config['sites'].extend(s for s in detail['productionAuditSites'] if s['va'] not in addresses)
 return config
recorder.capture_configuration=experimental
r=run(Path('.').resolve(),Path('D:/wenjian/moxing/qt5/waw-re-pair-20261027-a'),90,[23254,23255],reuse=True,production=True,stress_cycles=4,protocol=0)
p=Path('log/re_pair_transfer_instruction_regression90_20261114.json')
p.write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:r.get(k) for k in ('status','common_crc_frames','equal_common_crc_frames','cleanup','output_directory')},ensure_ascii=False))
print(json.dumps(r.get('fixture_validation',{}).get('issues',[]),ensure_ascii=False))

