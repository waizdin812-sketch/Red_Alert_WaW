"""Verify existing AI entries are preserved and new references resolve."""
import configparser,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tools.ai_cover_experiment.install import ai_patch,MixReader
original=MixReader(Path('expandmd99.mix').read_bytes()).extract_raw('aimd.ini')
def parse(b):
 p=configparser.ConfigParser(strict=False,interpolation=None);p.optionxform=str;p.read_string(b.decode('latin1'));return p
before=parse(original);after=parse(ai_patch(original))
for s in before.sections():
 for k,v in before[s].items():assert after[s][k]==v,(s,k)
assert after['WAWUK50F']['0']=='50,APOC'
assert after['WAWUK50T']['TaskForce']=='WAWUK50F'
assert after['WAWUK50T']['Script']=='WAWUK50S'
assert after['WAWUK50T']['Full']=='yes'
assert after['WAWUK50T']['AreTeamMembersRecruitable']=='no'
assert len(after['AITriggerTypes']['WAWUK50C'].split(','))==18
print('Existing AI keys unchanged; Ukraine 50 APOC references verified')
