"""Read incident ZIP evidence without extraction or target execution."""
import hashlib,json,zipfile,argparse,re
from pathlib import Path
import pefile
from triage_re_sync_case import parse_report_bytes,compare_blocks,compare_ring

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes();pe=pefile.PE(data=raw,fast_load=True);cases=[]
    for folder in ('1108','1111'):
        for path in sorted(Path('docs/RE',folder).glob('*.zip')):
            case={'archive':path.as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'members':[],'exceptions':[]};reports=[]
            with zipfile.ZipFile(path) as z:
                for info in z.infolist():
                    if info.file_size>32*1024*1024:raise ValueError('Member too large')
                    data=z.read(info);case['members'].append({'name':info.filename,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
                    if info.filename.upper().startswith('SYNC') and info.filename.upper().endswith('.TXT'):
                        reports.append(parse_report_bytes(data,info.filename,str(path)+'!'+info.filename))
                    elif info.filename.lower().startswith('except') and info.filename.lower().endswith('.txt'):
                        lines=data.decode('latin-1').splitlines()
                        def line(prefix):return next((x[len(prefix):].strip() for x in lines if x.startswith(prefix)),None)
                        eip=line('Exception occurred at ')
                        bs=next((x.split('  :',1)[1].strip() for x in lines if x.startswith('Bytes at CS:EIP')),None)
                        code=bytes.fromhex(bs) if bs else b''
                        actual=pe.get_data(int(eip,16)-pe.OPTIONAL_HEADER.ImageBase,len(code)) if eip else b''
                        regs=dict(re.findall('(Eip|Esp|Ebp|Eax|Ebx|Ecx|Edx|Esi|Edi):([0-9A-Fa-f]{8})',data.decode('latin-1')))
                        case['exceptions'].append({'file':info.filename,'eip':eip,'access':line('Access address:'),'version':line('Version:'),'registers':regs,'reported_code':code.hex(),'local_code':actual.hex(),'local_window_matches':bool(code) and code==actual})
            case['sync_reports']=[{k:r[k] for k in ('file','sha256','metadata','event','warnings')} for r in reports]
            if len(reports)>=2:
                case['ring']=compare_ring(reports);case['sections']=compare_blocks(reports,'sections');case['blocks']=compare_blocks(reports,'blocks')
            case['sync_comparison_status']='paired-snapshot-clues' if len(reports)>=2 else 'insufficient-reports';cases.append(case)
    out={'local_exe_sha256':hashlib.sha256(raw).hexdigest(),'cases':cases,'root_cause_confirmed':False,'limitations':['Matching code windows do not prove complete participant binary identity.','Ordinal snapshot differences are not first-writer proof.','Folder dates are labels; screenshots inventoried but not visually analyzed.']}
    with a.output.open('x',encoding='utf-8') as f:json.dump(out,f,ensure_ascii=False,indent=2)
    for c in cases:print(json.dumps({'archive':c['archive'],'exceptions':[(e['eip'],e['local_window_matches']) for e in c['exceptions']],'sync':[(r['file'],r['metadata'].get('frames')) for r in c['sync_reports']],'ring_differences':c.get('ring',{}).get('differing_slots'),'section_differences':[k for k,v in c.get('sections',{}).items() if v['different']]},ensure_ascii=True))
if __name__=='__main__':main()
