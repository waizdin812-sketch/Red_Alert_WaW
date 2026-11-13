"""Incident snapshots plus hash-guarded current-PE cumulative CRC experiment."""
import argparse, collections, hashlib, json, re, struct, zipfile, zlib
from pathlib import Path
import capstone, pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import *
from triage_re_sync_case import parse_report_bytes, compare_ring, compare_blocks
from export_infantry_pe_evidence import EXPECTED_SHA256

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():parser.error('Refusing overwrite')
    raw=Path('gamemd.exe').read_bytes();sha=hashlib.sha256(raw).hexdigest();assert sha==EXPECTED_SHA256
    pe=pefile.PE(data=raw,fast_load=True);base=pe.OPTIONAL_HEADER.ImageBase;image=pe.get_memory_mapped_image()
    decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_32)
    windows=[]
    for start,end in [(0x64f4e7,0x64f574),(0x64f601,0x64f68e),(0x524840,0x5248b5),(0x4a1d50,0x4a1d67),(0x4a1de0,0x4a1f48),(0x5237e8,0x5237ee)]:
        data=pe.get_data(start-base,end-start)
        windows.append(dict(start=hex(start),end=hex(end),bytes=data.hex(),instructions=[dict(va=hex(i.address),bytes=i.bytes.hex(),mnemonic=i.mnemonic,operands=i.op_str) for i in decoder.disasm(data,start)]))
    experiments=[]
    for values in ([1,2,3],[9,2,3]):
        u=Uc(UC_ARCH_X86,UC_MODE_32);u.mem_map(base,(max(len(image),pe.OPTIONAL_HEADER.SizeOfImage)+4095)&~4095);u.mem_write(base,image)
        u.mem_map(0x20000000,0x10000);u.mem_map(0x30000000,0x10000)
        def w(a,v):u.mem_write(a,struct.pack('<I',v))
        def r(a):return struct.unpack('<I',bytes(u.mem_read(a,4)))[0]
        acc=0x20001000;arr=0x20002000;vt=0x20003000;w(0xa8e34c,arr);w(0xa8e358,len(values));w(vt+0x34,0x4a1d50)
        for j,val in enumerate(values):w(arr+j*4,0x20004000+j*16);w(0x20004000+j*16,vt)
        for reg,value in [(UC_X86_REG_ESP,0x30008000),(UC_X86_REG_EBP,acc),(UC_X86_REG_EBX,0),(UC_X86_REG_ESI,0)]:u.reg_write(reg,value)
        logged=[];calls=[]
        def hook(e,a,size,_):
            if a==0x64f541:
                index=e.reg_read(UC_X86_REG_EDI);w(e.reg_read(UC_X86_REG_ESP),values[index]);e.reg_write(UC_X86_REG_ECX,acc);calls.append(index)
            elif a==0x7ca7d8:
                sp=e.reg_read(UC_X86_REG_ESP);logged.append(dict(index=r(sp+12),crc=hex(r(sp+16)),accumulator=hex(acc)));e.reg_write(UC_X86_REG_EIP,r(sp));e.reg_write(UC_X86_REG_ESP,sp+4)
        u.hook_add(UC_HOOK_CODE,hook);u.emu_start(0x64f52a,0x64f574,count=10000)
        assert u.reg_read(UC_X86_REG_EIP)==0x64f574 and calls==[0,1,2]
        expected=[];crc=0
        for v in values:crc=zlib.crc32(struct.pack('<I',v),crc);expected.append(hex(crc))
        assert [x['crc'] for x in logged]==expected
        experiments.append(dict(inputs=values,printed=logged,expected_cumulative=expected,independent=[hex(zlib.crc32(struct.pack('<I',v))) for v in values],passed=True))
    incidents=[]
    for folder in ('1108','1111'):
        for path in sorted(Path('docs/RE',folder).glob('*.zip')):
            if path.stem=='except48':continue
            reports=[];summaries=[]
            with zipfile.ZipFile(path) as z:
                for n in z.namelist():
                    if not (n.upper().startswith('SYNC') and n.upper().endswith('.TXT')):continue
                    data=z.read(n);rpt=parse_report_bytes(data,n,str(path)+'!'+n);reports.append(rpt)
                    event=rpt['event'];frame=event['frame']-event['delay'];slot=frame&255
                    summaries.append(dict(file=n,sha256=rpt['sha256'],bytes=len(data),metadata=rpt['metadata'],event=event,source_frame=frame,source_slot=slot,local_crc=rpt['ring'].get(slot),event_crc=event['crc'].zfill(8),mismatch=rpt['ring'].get(slot)!=event['crc'].zfill(8),last_category=list(rpt['sections'])[-1],tail=data[-130:].decode('latin-1'),section_count=len(rpt['sections']),ring_count=len(rpt['ring']),warnings=rpt['warnings']))
            item=dict(archive=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),reports=summaries)
            if len(reports)==2:
                item['ring']=compare_ring(reports);item['section_differences']={k:v for k,v in compare_blocks(reports,'sections').items() if v['different']}
                item['block_differences']={k:v for k,v in compare_blocks(reports,'blocks',8).items() if v['different']}
                identity={}
                for name in set(reports[0]['blocks'])|set(reports[1]['blocks']):
                    rows=[[re.sub(r'^Object [0-9]+: ', '',v) for _,v in r['blocks'].get(name,[])] for r in reports]
                    counters=[collections.Counter(x) for x in rows]
                    if counters[0]!=counters[1]:identity[name]=dict(left_only=list((counters[0]-counters[1]).elements())[:12],right_only=list((counters[1]-counters[0]).elements())[:12])
                item['state_multiset_differences_ignoring_object_ordinals']=identity
                indexes={}
                for name in item['section_differences']:
                    maps=[]
                    for rpt in reports:
                        rows=[re.fullmatch(r'([0-9]+) +([0-9a-fA-F]+)',s) for _,s in rpt['sections'][name]];maps.append({int(m[1]):m[2] for m in rows if m})
                    diff=[i for i in sorted(set(maps[0])|set(maps[1])) if maps[0].get(i)!=maps[1].get(i)]
                    indexes[name]=dict(counts=[len(m) for m in maps],first_different_printed_index=diff[0] if diff else None,different_index_count=len(diff),identity_limit='Printed index is array ordinal, not stable cross-client object ID; CRC is cumulative.')
                item['indexed_crc_differences']=indexes
            incidents.append(item)
    result=dict(binary_sha256=sha,producer_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),pe_dll_characteristics=hex(pe.OPTIONAL_HEADER.DllCharacteristics),dynamic_base_flag=bool(pe.OPTIONAL_HEADER.DllCharacteristics&0x40),infantry_type_vslot34=hex(struct.unpack('<I',pe.get_data(0x7eb644-base,4))[0]),windows=windows,experiments=experiments,incidents=incidents,limitations=['Actual PE loop and CRC helper executed; virtual object serializer replaced by explicit dword input adapter, fprintf stubbed; no live match replay.','Cumulative semantics proven for selected loop; identical structure observed BuildingType.','Object layer IDs not yet reverse-engineered as stable identity; multiset comparison preserves literal IDs.','Matching CRC cannot prove all state equal; missing participants prevent root-cause attribution.','No per-client binary/configuration manifests or pre-divergence input replay supplied.'])
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(output=str(args.output),experiments=len(experiments),incidents=len(incidents),sha256=sha)))

if __name__=='__main__':main()
