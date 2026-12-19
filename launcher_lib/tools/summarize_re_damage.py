"""Summarize observed damage sources without inferring the intended test action."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path


def summarize(capture):
    area=Counter();damage=Counter();objects=defaultdict(lambda:dict(count=0,health=set(),damage=set()))
    examples=[]
    with (capture/'events.jsonl').open(encoding='utf-8') as stream:
        for line in stream:
            r=json.loads(line)
            if r['kind']=='area-enter':
                v=r['inputs'];area[(r['caller']['module'],r['caller']['rva'],v['damage'],v['source_pointer'],v['warhead_pointer'])]+=1
            elif r['kind']=='damage-enter':
                v=r['inputs'];damage[(r['name'],r['caller']['module'],r['caller']['rva'],v['damage'],v['attacker_pointer'])]+=1
                key=(r['object']['pointer'],r['object']['candidate_id'])
                o=objects[key];o['count']+=1;o['health'].add(r['object'].get('health'));o['damage'].add(v['damage'])
                if v['attacker_pointer']!='0x0' and len(examples)<6: examples.append(r)
    return dict(area_groups=[dict(key=k,count=n) for k,n in area.most_common()],
        damage_groups=[dict(key=k,count=n) for k,n in damage.most_common()],
        objects=[dict(pointer=k[0],candidate_id=k[1],count=v['count'],health_values=sorted(v['health']),damage_values=sorted(v['damage'])) for k,v in objects.items()],
        attributed_damage_examples=examples,
        limitation='Non-null attacker is not proof of fixture unit identity; type/owner confirmation still required.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=summarize(args.capture)
    if args.output: args.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result))


if __name__=='__main__': main()
