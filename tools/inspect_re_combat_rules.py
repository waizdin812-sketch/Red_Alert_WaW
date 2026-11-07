"""Read selected actual MIX rule definitions without creating loose game INIs."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from launcher_lib.utils.basereader import MixReader


def main():
    root=Path(__file__).resolve().parents[1]
    rules=MixReader((root/'expandmd99.mix').read_bytes()).findini('rulesmd.ini')
    print(type(rules).__name__)
    for name in ['GAAIRC','AMRADR','CAOILD','HTNK','MTNK','ORCA','BEAG','GTGCAN']:
        entry=rules.get(name.lower())
        if entry:
            print(name,json.dumps(entry,ensure_ascii=True)[:2500])
            for weapon_key in ('primary','secondary'):
                weapon=rules.get(entry.get(weapon_key,''),{})
                if weapon:
                    print('weapon',entry[weapon_key],json.dumps(weapon))
                    print('warhead',weapon.get('warhead'),json.dumps(rules.get(weapon.get('warhead',''),{}))[:1600])
    print('airfields',[(k,{x:v.get(x) for x in ('numberofdocks','helipad','factory','aircrafttype')}) for k,v in rules.items() if 'numberofdocks' in v][:20])
    for path in list((root/'Maps').glob('*.map'))[:12]:
        section=''
        for line in path.read_text(encoding='utf-8',errors='replace').splitlines():
            if line.startswith('['): section=line
            elif section in ('[Units]','[Aircraft]') and '=' in line:
                print('map_example',path.name,section,line)
                break


if __name__=='__main__': main()
