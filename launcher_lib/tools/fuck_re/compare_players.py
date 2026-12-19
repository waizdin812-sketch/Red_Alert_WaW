"""Find the first observed differences across players in the same game."""
import argparse
from contextlib import ExitStack, closing, contextmanager
from itertools import combinations
import json
from pathlib import Path
import re
import subprocess
import sys
import struct
import tempfile

if __package__:
    from .decode_history import history_records
    from .expand_history import HERE, expanded_path, plain_path
else:
    from decode_history import history_records
    from expand_history import HERE, expanded_path, plain_path

def fields(line):
    return dict(re.findall(rb'(\w+)=([^\s]+)',line))

@contextmanager
def selected_window(path, trigger):
    """Use complete, explicitly bounded exports; never mix matches or sampling phases."""
    with plain_path(path) as plain, plain.open('rb') as src:
        windows=[]
        interrupted=[]
        start=None
        for line in src:
            if line.startswith(b'[Fuck_RE] HISTORY_BEGIN '):
                if start is not None:interrupted.append(header[b'trigger'].decode())
                start=src.tell()-len(line)
                header=fields(line)
                fingerprint=None
            elif start is not None and line.startswith(b'[Fuck_RE] exe_sha256='):
                fingerprint=fields(line)[b'exe_sha256'].decode()
            elif start is not None and line.startswith(b'[Fuck_RE] HISTORY_END '):
                if header[b'trigger']!=fields(line)[b'trigger']:raise ValueError('mismatched export footer')
                windows.append((header,start,src.tell(),fingerprint))
                start=None
        if start is not None:interrupted.append(header[b'trigger'].decode())
        if interrupted:print(f'{path}: ignoring incomplete exports at {interrupted}',file=sys.stderr)
        choices=[w for w in windows if trigger is None or int(w[0][b'trigger'])==trigger]
        if not choices:raise ValueError(f'{path}: no matching export')
        sync=[w for w in choices if w[0][b'reason'].startswith(b'SYNC')]
        header,start,end,fingerprint=(sync or choices)[-1]
        with tempfile.TemporaryDirectory(prefix='re-player-') as directory:
            selected=Path(directory)/'DEBUG.txt'
            src.seek(start)
            with selected.open('wb') as out:
                remaining=end-start
                while remaining:
                    block=src.read(min(1024*1024,remaining))
                    if not block:raise ValueError('truncated export')
                    out.write(block)
                    remaining-=len(block)
            yield selected,header,fingerprint

def identity(frame,address):
    if address in (None,'0x0'):return None
    obj=frame['objects'].get(address)
    if obj:
        # Type definitions use their rules ID across clients. Instances use the game UID.
        if 'type_id' in obj and 'type_address' not in obj and obj.get('type_id'):
            return (obj['rtti'],obj['type_id'])
        return (obj['rtti'],obj['uid'])
    ref=frame['references'].get(address)
    if ref and ref['valid']&1:return (ref.get('rtti'),ref['uid'])
    return ('unresolved',)

def reference_uid(frame,address):
    if address in (None,'0x0'):return None
    obj=frame['objects'].get(address)
    if obj:return obj['uid']
    ref=frame['references'].get(address)
    return ref['uid'] if ref and ref['valid']&1 else 'unresolved'

def describe(frame,group,index):
    members=frame['memberships'].get(group,[])
    if index>=len(members):return 'absent',{}
    address=members[index]
    obj=frame['objects'].get(address,{})
    return f"{obj.get('type_id') or '?'} uid={obj.get('uid','?')} rtti={obj.get('rtti','?')}",obj

def unit_fields(frame,obj):
    facts={k:obj[k] for k in ('position','health','mission','queued_mission',
                                'type_id') if k in obj}
    # DirectionClass uses the low 16 bits. The upper word can differ even
    # when the full game angle (and the native CRC) is identical.
    for key,label in (('facing_current_raw','facing16'),('turret_current_raw','turret_facing16')):
        if key in obj:facts[label]=obj[key]&0xffff
    for k in ('owner','target','shooter'):
        if k in obj:facts[k]=reference_uid(frame,obj[k])
    motion=frame['locomotors'].get(obj.get('address'),{})
    for k in ('track_number','track_index','speed_accum'):
        if k in motion:facts[k]=motion[k]
    return facts

def evidence(frame,obj):
    facts=unit_fields(frame,obj)
    if obj.get('rtti') in (1,2,6,15):
        raw=bytes.fromhex(obj['raw'])
        word=lambda at:struct.unpack_from('<I',raw,at)[0]
        for at in (0x158,0x160):
            facts[f'Techno double @0x{at:x} (bytes)']=raw[at:at+8].hex()
        for at in (0x168,0x240,0x2ec,0x1fc):
            facts[f'Techno timer @0x{at:x} (start,duration)']=(word(at),word(at+8))
        if obj['rtti']!=6:facts['destination']=reference_uid(frame,hex(word(0x5a4)))
        def array(at,count,refs):
            if not 0<count<=100000:return ()
            data=frame['external_blocks'].get(hex(word(at)),'')
            end=min(count*8,len(data)//8*8)
            values=struct.iter_unpack('<I',bytes.fromhex(data[:end]))
            return tuple(reference_uid(frame,hex(v)) if refs else v for v, in values)
        for at,count_at in ((0x45c,0x468),(0x474,0x480)):
            count=word(count_at)
            facts[f'Techno references @0x{at:x}']=(count,array(at,count,True))
            if at==0x45c:facts['Techno threat values']=array(0x444,count,False)
    return facts

def sequence(frame,obj):
    if obj.get('rtti')!=16:return None
    data=bytes.fromhex(obj['raw'])
    if len(data)<0xe40:return None
    address=hex(struct.unpack_from('<I',data,0xe3c)[0])
    block=frame['external_blocks'].get(address)
    return bytes.fromhex(block)[:1512] if block is not None else None

def object_evidence(a,b,group,index):
    label_a,left=describe(a,group,index)
    label_b,right=describe(b,group,index)
    result=[f'index={index}  A[{label_a}]  B[{label_b}]']
    aa,bb=evidence(a,left),evidence(b,right)
    for name in sorted(aa.keys() | bb.keys()):
        if aa.get(name)!=bb.get(name):result.append(f'{name} {aa.get(name)} -> {bb.get(name)}')
    x,y=sequence(a,left),sequence(b,right)
    if x!=y:
        if x is None or y is None:result.append('InfantryType sequence availability differs')
        else:
            offsets=[i for i,(u,v) in enumerate(zip(x,y)) if u!=v]
            if offsets:result.append('InfantryType sequence byte offsets '+', '.join(f'{i} ({x[i]:02x}/{y[i]:02x})' for i in offsets[:8]))
            if len(x)!=len(y):result.append(f'sequence size {len(x)}/{len(y)}')
    return ' | '.join(result)

def differences(a,b,groups,reported):
    for key in ('crc','rng_raw','layer_crc'):
        if key in reported or a[key]==b[key]:continue
        if key=='rng_raw':
            x,y=bytes.fromhex(a[key]),bytes.fromhex(b[key])
            pos=next((i for i,(u,v) in enumerate(zip(x,y)) if u!=v),min(len(x),len(y)))
            yield key,f'RNG first different byte offset {pos}, next random {a["random_number"]}/{b["random_number"]}'
        else:yield key,f'{a[key]} / {b[key]}'
    if 'crc_history' not in reported:
        x=a['native_globals'].get('crc_history',[]);y=b['native_globals'].get('crc_history',[])
        if x!=y:
            indices=[i for i,(u,v) in enumerate(zip(x,y)) if u!=v]
            yield 'crc_history',f'first differing slots {indices[:8]}, ring lengths {len(x)}/{len(y)}'
    for group in groups:
        if group in reported:continue
        x=a['native_crc'].get(group,[]);y=b['native_crc'].get(group,[])
        if x!=y:
            # Animation sections can skip indices in the ordered object vector.
            xx={v['index']:v['value'] for v in x};yy={v['index']:v['value'] for v in y}
            i=next(i for i in sorted(xx.keys()|yy.keys()) if xx.get(i,'absent')!=yy.get(i,'absent'))
            yield group,f'CRC {xx.get(i,"absent")}/{yy.get(i,"absent")} | '+object_evidence(a,b,group,i)
        else:
            ma=a['memberships'].get(group,[]);mb=b['memberships'].get(group,[])
            idx=next((i for i,(u,v) in enumerate(zip(ma,mb)) if identity(a,u)!=identity(b,v)),None)
            if idx is None and len(ma)!=len(mb):idx=min(len(ma),len(mb))
            if idx is not None:yield group,'membership order/identity | '+object_evidence(a,b,group,idx)

    # A prior cumulative mismatch can mask a later, independent unit change.
    # Match live units by simulation UID and resolve pointers on their own client.
    for group in ('Infantry CRCs','Unit CRCs','Aircraft CRCs','Building CRCs'):
        def units(frame):
            objects=(frame['objects'].get(addr,{}) for addr in frame['memberships'].get(group,[]))
            return {o['uid']:o for o in objects if o.get('rtti') in (1,2,6,15)}
        left,right=units(a),units(b)
        for uid in sorted(left.keys() & right.keys()):
            aa=unit_fields(a,left[uid]);bb=unit_fields(b,right[uid])
            for name in sorted(aa.keys() | bb.keys()):
                key=f'{group} uid={uid} {name}'
                if key not in reported and aa.get(name)!=bb.get(name):
                    yield key,f'{left[uid].get("type_id")} {aa.get(name)} / {bb.get(name)}'

def samples(path,layout):
    for kind,record in history_records(path,layout):
        if kind=='frame':yield (0,record['frame']),record
        elif kind=='trigger_snapshot':yield (1,record['frame']),record
        elif kind=='end':
            if int(record.get('verification',{}).get('render_errors',1)) or int(record.get('verification',{}).get('missing_cumulative_crc',1)):
                raise ValueError(f'{path}: incomplete checksum coverage')

def compare(paths,trigger=None):
    layout=json.loads((HERE/'layout.json').read_text())
    groups=[g['name'] for g in layout['groups']]
    found=False
    with ExitStack() as stack:
        windows=[stack.enter_context(selected_window(p,trigger)) for p in paths]
        for path,(_,hdr,exe) in zip(paths,windows):
            if exe!=layout['exe_sha256']:raise ValueError(f'{path}: missing or different executable hash')
            print(f'{path}  trigger={hdr[b"trigger"].decode()} reason={hdr[b"reason"].decode()} '
                  f'history={hdr[b"first"].decode()}..{hdr[b"last"].decode()}')
        # Pairwise intersection preserves A/B evidence even if a third client retained fewer frames.
        expanded=[stack.enter_context(expanded_path(selected)) for selected,_,_ in windows]
        for i,j in combinations(range(len(paths)),2):
            h1=windows[i][1];h2=windows[j][1]
            if h1.get(b'phase')!=h2.get(b'phase'):raise ValueError('different logic-frame sampling phases')
            reported=set();matched=0;trigger_matched=False
            print(f'A={paths[i]}  B={paths[j]}')
            with closing(samples(expanded[i],layout)) as a, closing(samples(expanded[j],layout)) as b:
                x=next(a,None);y=next(b,None)
                while x is not None and y is not None:
                    if x[0]<y[0]:x=next(a,None);continue
                    if y[0]<x[0]:y=next(b,None);continue
                    phase,number=x[0]
                    if not phase or (h1[b'reason']==h2[b'reason'] and h1[b'reason'].startswith(b'SYNC')):
                        if x[1]['issues'] or y[1]['issues']:raise ValueError(f'incomplete capture at frame {number}')
                        if phase:trigger_matched=True
                        else:matched+=1
                        for category,detail in differences(x[1],y[1],groups,reported):
                            print(f'  {"trigger" if phase else "frame"} {number} | {category} | {detail}')
                            reported.add(category);found=True
                    x=next(a,None);y=next(b,None)
                # Read the rest, including validation in the export footer.
                for _ in a:pass
                for _ in b:pass
            if not matched:raise ValueError('no common completed logic frames')
            print(f'  {matched} common history frames, aligned trigger={trigger_matched}, first-difference findings={len(reported)}')
    return found

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('debug',nargs='+',type=Path)
    parser.add_argument('--trigger',type=int,help='select this export instead of the last SYNC (or manual) export')
    args=parser.parse_args()
    if len(args.debug)<2:parser.error('supply at least two player logs')
    try:raise SystemExit(1 if compare(args.debug,args.trigger) else 0)
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError) as exc:parser.exit(2,f'Comparison incomplete: {exc}\n')
