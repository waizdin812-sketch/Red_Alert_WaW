"""Find deployment-range comparison candidates in byte-verified retained CFGs."""
import hashlib,json
from pathlib import Path
import pefile
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    raw=Path('gamemd.exe').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==EXPECTED_SHA256
    pe=pefile.PE(data=raw); image=pe.get_memory_mapped_image();base=pe.OPTIONAL_HEADER.ImageBase
    hits={};sources=[]
    for p in sorted(Path('log').glob('gamemd_infantry_*.json')):
        try:d=json.loads(p.read_text(encoding='utf-8'))
        except (ValueError,UnicodeError):continue
        if d.get('schema')!='infantry-pe-evidence-v1' or d.get('binary_sha256')!=EXPECTED_SHA256:continue
        for w in d.get('walks',[]):
            if w.get('limit_hit') or w.get('issues') or w.get('overlapping_instruction_bytes'):continue
            ins=w['instructions']
            for n,i in enumerate(ins):
                # Restrict candidates to known Infantry code region. Constants
                # may describe unrelated values: record context, not semantics.
                va=int(i['va'],16)
                if not 0x517000<=va<0x525000 or i.get('mnemonic')!='cmp':continue
                operand=i.get('operands','')
                if operand.rsplit(', ',1)[-1] not in ('0x1b','0x1c','0x1d','0x1e','0x1f'):continue
                context=ins[max(0,n-5):n+3]
                for row in context:
                    a=int(row['va'],16);b=bytes.fromhex(row['bytes'])
                    assert image[a-base:a-base+len(b)]==b,(p,row['va'])
                hit=hits.setdefault(i['va'],{'instruction':i,'context':context,'sources':[],'field_6c4_in_context':any('0x6c4]' in r.get('operands','') for r in context)})
                hit['sources'].append({'path':str(p),'entry':w['entry']})
        sources.append(str(p))
    out=Path('log/gamemd_deployment_inline_candidates_20261111.json')
    with out.open('x',encoding='utf-8') as f:json.dump({'sha256':EXPECTED_SHA256,'candidates':list(hits.values()),'source_count':len(sources),'limitations':['Only retained clean direct CFG walks and selected Infantry address region; not a whole-binary completeness claim.','Comparison constants are candidates, not proven deployment checks. Context field presence does not establish register dataflow.','All emitted context instruction bytes rechecked against current PE.']},f,indent=2)
    print(json.dumps({'output':str(out),'candidates':len(hits),'with_6c4_context':sum(h['field_6c4_in_context'] for h in hits.values())}))
if __name__=='__main__':main()
