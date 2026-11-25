"""Decode Fuck_RE schema-2 DEBUG history without executing game code."""
import argparse
from contextlib import contextmanager
import json
import re
import struct
from pathlib import Path

if __package__:
    from .expand_history import expanded_path
else:
    from expand_history import expanded_path

@contextmanager
def open_debug(path, mode='rt', **kwargs):
    with expanded_path(path) as plain, plain.open(mode, **kwargs) as stream:
        yield stream

def preview_native_rng(state):
    """Return 0x65C780's result without advancing the archived RNG."""
    if len(state)!=1012:return None
    if state[0]:return 0
    first,second=struct.unpack_from('<II',state,4)
    if first>=250 or second>=250:return None
    return struct.unpack_from('<I',state,12+4*first)[0]^struct.unpack_from('<I',state,12+4*second)[0]

def native_facing(data,offset,frame):
    target,initial,start,_,duration,speed=struct.unpack_from('<6I',data,offset)
    def signed(n,bits):
        n&=(1<<bits)-1
        return n-(1<<bits) if n&(1<<(bits-1)) else n
    speed=signed(speed,16)
    if speed<=0:return target
    remaining=signed(duration,32)
    if start!=0xffffffff:
        elapsed=signed(frame-start,32)
        if elapsed>=remaining:return target
        remaining=signed(duration-elapsed,32)
    if not remaining:return target
    delta=signed(target-initial,16)
    steps=signed(abs(delta)//speed,16)
    if steps<=0:return target
    correction=(abs(delta)//steps)*(-1 if delta<0 else 1)*remaining
    return (target&0xffff0000)|((target-correction)&65535)

def unpack_runs(data, prior, size):
    out=bytearray(prior[:size])
    out.extend(bytes(size-len(out)))
    at=pos=0
    while at<len(data):
        if at+4>len(data):raise ValueError('short run')
        tag=struct.unpack_from('<I',data,at)[0];at+=4
        n=tag&0x7fffffff
        if not n or n>size-pos:raise ValueError('invalid run size')
        if not tag&0x80000000:
            if at+n>len(data):raise ValueError('short literal')
            if not prior or pos>=len(prior):
                out[pos:pos+n]=data[at:at+n]
            else:
                original=int.from_bytes(out[pos:pos+n],'little')
                delta=int.from_bytes(data[at:at+n],'little')
                out[pos:pos+n]=(original^delta).to_bytes(n,'little')
            at+=n
        pos+=n
    if pos!=size:raise ValueError('incomplete frame')
    return bytes(out)

def parse_frame(raw,layout):
    at=0
    def u32():
        nonlocal at
        if at+4>len(raw):raise ValueError('short frame')
        n=struct.unpack_from('<I',raw,at)[0];at+=4;return n
    if u32()!=0x32485246:raise ValueError('bad frame magic')
    frame=u32();crc=u32();n=u32();rng=raw[at:at+n];at+=n
    objects={};memberships={}
    types={t['vtable']:t for t in layout['types']}
    for _ in range(u32()):
        group=u32();count=u32();members=[]
        for _ in range(count):
            address=u32();size=u32();members.append(address)
            if size in (0,0xffffffff,0xfffffffe):continue
            data=raw[at:at+size];at+=size
            if len(data)!=size:raise ValueError('short object')
            vt=struct.unpack_from('<I',data)[0]
            uid=struct.unpack_from('<I',data,0x10)[0]
            info=types.get(vt,{})
            obj=dict(address=hex(address),uid=uid,rtti=info.get('rtti'),size=size,raw=data.hex())
            def field(offset,fmt='<I'):
                return struct.unpack_from(fmt,data,offset)[0] if offset+struct.calcsize(fmt)<=size else None
            if obj['rtti'] in (1,2,6,15,4,8,22,24,36,41):
                obj.update(position=[field(x,'<i') for x in (0x9c,0xa0,0xa4)],health=field(0x6c,'<i'))
            if obj['rtti'] in (1,2,6,15):
                obj.update(type_address=hex(field({1:0x6c4,2:0x6c4,6:0x520,15:0x6c0}[obj['rtti']]) or 0),target=hex(field(0x2b4) or 0),owner=hex(field(0x21c) or 0),mission=field(0xac,'<i'),queued_mission=field(0xb4,'<i'),facing_state=data[0x388:0x3b8].hex())
                obj['facing_current_raw']=native_facing(data,0x388,frame)
                obj['turret_current_raw']=native_facing(data,0x3a0,frame)
                obj['facing256']=(((obj['facing_current_raw']>>7)+1)>>1)&255
                obj['turret256']=(((obj['turret_current_raw']>>7)+1)>>1)&255
            if obj['rtti']==4:
                obj['type_address']=hex(field(0xc8) or 0)
            if obj['rtti']==8:
                obj.update(type_address=hex(field(0xac) or 0),shooter=hex(field(0xb0) or 0),target=hex(field(0x10c) or 0))
            if obj['rtti'] in (3,5,7,9,10,14,16,18,21,23,25,27,28,30,32,33,35,37,39,40,42,45,46,49,50,59):
                obj['type_id']=data[0x24:0x3c].split(bytes([0]))[0].decode('ascii',errors='replace')
            objects[hex(address)]=obj
        memberships[layout['groups'][group]['name']]=[hex(a) for a in members]
    native_globals={}
    if at<len(raw):
        if u32()!=0x33585445:raise ValueError('unknown extension')
        for _ in range(u32()):
            size=u32()
            if size not in (262*4,263*4,265*4) or at+size>len(raw):raise ValueError('bad globals extension')
            values=[u32() for _ in range(size//4)]
            native_globals=dict(fps_total=values[0],fps_samples=values[1],
                average_fps=values[0]//values[1] if values[1] else 0,
                max_ahead=values[2],latency=values[3],game_speed=values[4],
                frame_send_rate=values[5],crc_history=values[6:262],
                session_type=values[262] if len(values)>262 else None,
                x87_control=values[263] if len(values)>263 else None,
                integer_control=values[264] if len(values)>264 else None)
    locomotors={}
    if at<len(raw):
        if u32()!=0x33434f4c:raise ValueError('unknown motion extension')
        for _ in range(u32()):
            address,loco,valid,track,index,speed=[u32() for _ in range(6)]
            signed=lambda x:x if x<0x80000000 else x-0x100000000
            locomotors[hex(address)]=dict(address=hex(loco),valid=valid,
                track_number=signed(track) if valid&1 else None,
                track_index=signed(index) if valid&2 else None,
                speed_accum=signed(speed) if valid&4 else None)
    external={}
    if at<len(raw):
        if u32()!=0x33545845:raise ValueError('unknown external extension')
        for _ in range(u32()):
            address,size=u32(),u32()
            if size>len(raw)-at:raise ValueError('short external block')
            external[hex(address)]=raw[at:at+size].hex();at+=size
    references={}
    if at<len(raw):
        if u32()!=0x33464552:raise ValueError('unknown references extension')
        for _ in range(u32()):
            address,valid,uid,rtti=[u32() for _ in range(4)]
            references[hex(address)]=dict(valid=valid,uid=uid if valid&1 else None,
                                          rtti=rtti if valid&2 else None)
    colors,coords={},{}
    if at<len(raw):
        if u32()!=0x31504552:raise ValueError('unknown report details')
        for _ in range(u32()):
            address,size=u32(),u32()
            if size>len(raw)-at:raise ValueError('short player color')
            colors[hex(address)]=raw[at:at+size].decode('ascii',errors='replace');at+=size
        for _ in range(u32()):
            address,rtti,x,y,valid=[u32() for _ in range(5)]
            coords[hex(address)]=dict(rtti=rtti,xy=[int.from_bytes(v.to_bytes(4,'little'),'little',signed=True) for v in (x,y)] if valid else None)
    network={}
    if at<len(raw):
        if u32()!=0x3154454e:raise ValueError('unknown network extension')
        def fixed(size):
            nonlocal at
            if size>len(raw)-at:raise ValueError('short report string')
            value=raw[at:at+size].split(b'\0',1)[0];at+=size
            return value.decode('utf8',errors='replace')
        def ip(word):return '.'.join(str(x) for x in word.to_bytes(4,'little'))
        network['local_complete']=bool(u32())
        network['local_addresses']=[ip(u32()) for _ in range(u32())]
        peers=[]
        for _ in range(8):
            name=fixed(64)
            fields=[u32() for _ in range(10)]
            if name:
                peers.append(dict(name=name,address=ip(fields[8]),max_rtt=fields[0],resends=fields[1],
                    lost=fields[2],percent_lost=fields[3],max_average_rtt=fields[4],frame_stalls=fields[5],command_stalls=fields[6]))
        network.update(peers=peers,version=fixed(48),short_version=fixed(48),author=fixed(48),build=u32())
        network['build_filetime']=u32()+(u32()<<32)
        network.update(cpu_vendor=fixed(12),cpu_signature=u32(),cpu_features=u32())
    mp_slot=None
    if at<len(raw):
        if u32()!=0x3153504d:raise ValueError('unknown MPDEBUG extension')
        index,size=u32(),u32()
        mp_slot={'index':index,'present':bool(size)}
        if size:
            if size!=0x33c or size>len(raw)-at:raise ValueError('short MPDEBUG header')
            header=raw[at:at+size];at+=size
            crc,random,slot_frame=struct.unpack_from('<IiI',header)
            mp_slot.update(frame=slot_frame,crc=hex(crc),random_number=random,
                           header_raw=header.hex(),players=[],groups={})
            def name(data,offset,limit):
                return data[offset:offset+limit].split(b'\0',1)[0].decode('latin1')
            for i in range(8):
                pos=0xc+i*0x5c
                player=struct.unpack_from('<i',header,pos+0x38)[0]
                if player!=-1:
                    mp_slot['players'].append(dict(id=player,name=name(header,pos,20),
                        human=bool(header[pos+0x14]),color=name(header,pos+0x15,35),
                        house_type=name(header,pos+0x3c,32)))
            groups=['Infantry','Unit','Aircraft','Building',*[f'MapLayer{i}' for i in range(5)],'LogicLayer']
            for i,group in enumerate(groups):
                count=u32();stride=0x68 if i<4 else 0x28
                if count>(len(raw)-at)//stride:raise ValueError('short MPDEBUG group')
                rows=[]
                for _ in range(count):
                    data=raw[at:at+stride];at+=stride
                    coord,typ=struct.unpack_from('<Ii',data)
                    row=dict(coord=hex(coord),type_index=typ,type=name(data,8,24),raw=data.hex())
                    if i<4:
                        row.update(owner=struct.unpack_from('<b',data,0x20)[0],facing=data[0x64],
                                   mission=data[0x66],target=name(data,0x28,24),
                                   target_index=struct.unpack_from('<i',data,0x24)[0])
                        if i!=3:
                            row.update(navigation=name(data,0x44,24),navigation_index=struct.unpack_from('<i',data,0x40)[0])
                        if i==0:row['speed']=struct.unpack_from('<b',data,0x67)[0]
                        if i==1:
                            row['turret_facing']=data[0x65]
                            row['speed_accum'],row['track_number'],row['track_index']=struct.unpack_from('<ihh',data,0x5c)
                    else:
                        row['rtti']=struct.unpack_from('<h',data,0x24)[0]
                        row['owner']=struct.unpack_from('<b',data,0x20)[0]
                    rows.append(row)
                mp_slot['groups'][group]=rows
    if at!=len(raw):raise ValueError('trailing frame bytes')
    for obj in objects.values():
        if 'type_address' in obj:obj['type_id']=objects.get(obj['type_address'],{}).get('type_id')
    return dict(frame=frame,crc=hex(crc),rng_raw=rng.hex(),random_number=preview_native_rng(rng),objects=objects,memberships=memberships,native_globals=native_globals,locomotors=locomotors,external_blocks=external,references=references,player_colors=colors,report_coordinates=coords,network=network,mpdebug_slot=mp_slot)

def history_records(path,layout):
    current=None;frame=None;packed=bytearray();prior=b''
    def finish():
        nonlocal prior,frame,packed
        if frame is None:return
        if len(packed)!=frame['packed']:raise ValueError('truncated history frame')
        prior=unpack_runs(packed,b'' if frame['key'] else prior,frame['raw'])
        parsed=parse_frame(prior,layout);parsed['issues']=frame['issues']
        if parsed['frame']!=frame['number']:raise ValueError('frame header mismatch')
        parsed['native_crc']=frame.get('native_crc',{})
        parsed['layer_crc']=frame.get('layer_crc',{})
        for key in ('read_us','capture_us'):
            if key in frame:parsed[key]=frame[key]
        kind='trigger_snapshot' if frame.get('trigger') else 'frame'
        frame=None;packed=bytearray()
        return kind,parsed
    with open_debug(path,encoding='utf-8',errors='replace') as stream:
        for line in stream:
            if '[Fuck_RE] HISTORY_BEGIN ' in line:
                if current is not None:raise ValueError('incomplete history before next dump')
                current={'behavior':[]};prior=b'';frame=None;packed=bytearray()
                yield 'begin',line.strip()
            elif current is not None and line.startswith('[Fuck_RE] OffendingEvent '):
                fields=dict(re.findall(r'(\w+)=([^\s]+)',line))
                if 'status' in fields:
                    current['offending_event']={'status':fields['status']}
                else:
                    current['offending_event']=dict(type=int(fields['Type']),frame=int(fields['Frame']),
                        id=int(fields['ID']),crc=fields['CRC'],command_count=int(fields['CommandCount']),
                        delay=int(fields['Delay']))
            elif current is not None and line.startswith('[Fuck_RE] event_raw='):
                value=bytes.fromhex(line.strip().split('=',1)[1])
                if len(value)!=14:raise ValueError('bad raw offending event size')
                current['event_raw']=value.hex()
            elif current is not None and line.startswith('[Fuck_RE] FRAME '):
                if frame is not None:yield finish()
                frame={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
            elif current is not None and line.startswith('[Fuck_RE] TRIGGER_SNAPSHOT '):
                if frame is not None:yield finish()
                frame={k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',line)}
                frame['trigger']=True
            elif current is not None and line.startswith('[Fuck_RE] TRIGGER_END '):
                if frame is not None:yield finish()
            elif frame is not None and line.startswith('[Fuck_RE] native_crc '):
                m=re.fullmatch(r'\[Fuck_RE\] native_crc group="([^"]+)" index=(\d+) (?:value=([0-9a-fA-F]+)|status=unavailable) cumulative=1',line.strip())
                if not m:raise ValueError('bad native checksum row')
                group,index,value=m.groups()
                frame.setdefault('native_crc',{}).setdefault(group,[]).append(dict(index=int(index),value=value))
            elif frame is not None and line.startswith('[Fuck_RE] layer_crc '):
                fields=dict(re.findall(r'(\w+)=([^\s]+)',line))
                frame.setdefault('layer_crc',{})[fields['group']]=fields.get('value')
            elif current is not None and line.startswith('[Fuck_RE] behavior '):
                current['behavior'].append(line.strip().removeprefix('[Fuck_RE] behavior '))
            elif current is not None and line.startswith(('[Fuck_RE] verification ','[Fuck_RE] retention ')):
                kind=line.split()[1]
                current[kind]=dict(re.findall(r'(\w+)=([^\s]+)',line))
            elif current is not None and line.startswith('[Fuck_RE] DATA '):
                packed.extend(bytes.fromhex(line.split('DATA ',1)[1].strip()))
            elif current is not None and line.startswith('[Fuck_RE] HISTORY_END '):
                if frame is not None:yield finish()
                yield 'end',current
                current=None
    if current is not None:raise ValueError('incomplete history dump')


def decode_debug(path,layout):
    dumps=[]
    for kind,value in history_records(path,layout):
        if kind=='begin':current={'header':value,'frames':[]}
        elif kind=='frame':current['frames'].append(value)
        elif kind=='trigger_snapshot':current[kind]=value
        else:
            current.update(value)
            dumps.append(current)
    return dumps


def write_json(path,layout,output):
    # Keep one expanded frame in RAM even for multi-gigabyte exports.
    output.write('[')
    dumps=0
    for kind,value in history_records(path,layout):
        if kind=='begin':
            if dumps:output.write(',')
            output.write('{"header":')
            json.dump(value,output,ensure_ascii=False)
            output.write(',"frames":[')
            frames=0
            frames_closed=False
        elif kind=='frame':
            if frames:output.write(',')
            json.dump(value,output,ensure_ascii=False)
            frames+=1
        else:
            if not frames_closed:
                output.write(']')
                frames_closed=True
            items={kind:value} if kind=='trigger_snapshot' else value
            for key,item in items.items():
                output.write(',');json.dump(key,output);output.write(':')
                json.dump(item,output,ensure_ascii=False)
            if kind=='end':
                output.write('}')
                dumps+=1
    output.write(']')
    return dumps


def main():
    p=argparse.ArgumentParser();p.add_argument('debug',type=Path);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    layout=json.loads(Path(__file__).with_name('layout.json').read_text())
    with args.output.open('x',encoding='utf-8') as f:
        try:
            count=write_json(args.debug,layout,f)
        except BaseException:
            f.close()
            args.output.unlink()
            raise
    print('Decoded',count,'history dumps')
if __name__=='__main__':main()
