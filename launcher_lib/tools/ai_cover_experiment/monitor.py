"""Read-only observer: OpenProcess QUERY_LIMITED_INFORMATION | VM_READ only."""
import ctypes as c,struct,json,time,datetime,argparse
from pathlib import Path
import psutil
ap=argparse.ArgumentParser();ap.add_argument('--seconds',type=int,default=600);args=ap.parse_args()
root=Path(__file__).resolve().parents[2]
matches=[p for p in psutil.process_iter(['exe']) if p.info['exe'] and Path(p.info['exe']).resolve()==root/'gamemd.exe']
if len(matches)!=1:raise RuntimeError('Expected one project game process')
pid=matches[0].pid;k=c.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[c.c_uint,c.c_int,c.c_uint];k.OpenProcess.restype=c.c_void_p
k.ReadProcessMemory.argtypes=[c.c_void_p,c.c_void_p,c.c_void_p,c.c_size_t,c.POINTER(c.c_size_t)]
k.CloseHandle.argtypes=[c.c_void_p]
h=k.OpenProcess(0x1000|0x10,False,pid)
if not h:raise c.WinError(c.get_last_error())
def read(a,n):
 b=c.create_string_buffer(n);got=c.c_size_t()
 if not k.ReadProcessMemory(h,a,b,n,c.byref(got)) or got.value!=n:raise OSError(hex(a))
 return b.raw
def u(a):return struct.unpack('<I',read(a,4))[0]
def s(a):return struct.unpack('<i',read(a,4))[0]
def name(p):return read(p+0x24,24).split(bytes(1))[0].decode('ascii',errors='replace') if p else ''
def array(a):
 n=s(a+16);p=u(a+4)
 if not 0<=n<=32768:raise ValueError('array count')
 return struct.unpack('<'+'I'*n,read(p,n*4)) if n else []
info=json.loads((root/'ai-cover-experiment.json').read_text());out=root/'.temp/ai-path-audit/live-monitor';out.mkdir(exist_ok=True)
log=out/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.jsonl')
print(json.dumps(dict(kind='attached',pid=pid,access='VM_READ only',log=str(log)),ensure_ascii=False),flush=True)
end=time.monotonic()+args.seconds
try:
 while time.monotonic()<end and psutil.pid_exists(pid):
  try:
   frame=s(0xa8ed84);houses={};types={}
   for hp in array(0xa80228):
    country=name(u(hp+0x34))
    if country=='Ukraine':houses[hp]=dict(index=s(hp+0x30),human=read(hp+0x1ec,1)[0],country=country,apoc=0,wounded=0,attacking=0,moving=0,tech=0,warfactories=0,teams=[])
   for p in array(0xa8ec78):
    try:
     b=read(p,0x220);hp=struct.unpack_from('<I',b,0x21c)[0]
     if hp not in houses or not b[0x90] or struct.unpack_from('<i',b,0x6c)[0]<=0:continue
     vt=struct.unpack_from('<I',b)[0];row=houses[hp]
     if vt==0x7f5c70:
      tp=u(p+0x6c4);tid=types.setdefault(tp,name(tp))
      if tid=='APOC':
       row['apoc']+=1;row['wounded']+=struct.unpack_from('<i',b,0x6c)[0]*100<s(tp+0xa0)*40
       m=struct.unpack_from('<i',b,0xac)[0];row['attacking']+=m in (1,15);row['moving']+=m==2
     elif vt==0x7e3ebc:
      tid=name(u(p+0x520));row['tech']+=tid=='NATECH';row['warfactories']+=tid in ('NAWEAP','NAWEAP2')
    except OSError:continue
   for t in array(0x8b40e8):
    try:
     hp=u(t+0x2c)
     if hp in houses:
      tid=name(u(t+0x24))
      if tid=='WAWUK50T':
       members=[];v=u(t+0x54);seen=set()
       while v and v not in seen and len(seen)<128:
        seen.add(v)
        if read(v+0x90,1)[0] and s(v+0x6c)>0:members.append(dict(p=hex(v),hp=s(v+0x6c),x=s(v+0x9c),y=s(v+0xa0),mission=s(v+0xac),target=u(v+0x2b4)))
        v=u(v+0x5d8)
       sc=u(t+0x28)
       houses[hp]['teams'].append(dict(p=hex(t),id=s(t+0x10),members=s(t+0x48),script=sc,line=s(sc+0x2c) if sc else None,units=members))
    except OSError:pass
   for fac in array(0xa83e30):
    try:
     hp=u(fac+0x6c);obj=u(fac+0x58)
     if hp in houses and obj and u(obj)==0x7f5c70:houses[hp].setdefault('producing',[]).append(name(u(obj+0x6c4)))
    except OSError:pass
   stats=list(struct.unpack('<8i',read(info['stats'],32)))
   regroup=list(struct.unpack('<8i',read(info['regroup_stats'],32))) if 'regroup_stats' in info else None
   row=dict(time=datetime.datetime.now().isoformat(timespec='seconds'),frame=frame,mode=s(0xa8b238),houses=list(houses.values()),stats=stats,regroup=regroup)
   line=json.dumps(row,ensure_ascii=False)
   with log.open('a',encoding='utf8') as f:f.write(line+'\n')
   (out/'latest.json').write_text(json.dumps(row,ensure_ascii=False,indent=2),encoding='utf8')
   compact=json.loads(line)
   for hh in compact['houses']:
    for tt in hh['teams']:tt.pop('units',None)
   print(json.dumps(compact,ensure_ascii=False),flush=True)
  except (OSError,ValueError) as e:print(json.dumps(dict(kind='read-retry',error=str(e))),flush=True)
  time.sleep(5)
finally:k.CloseHandle(h)
print(json.dumps(dict(kind='finished',pid=pid,log=str(log))),flush=True)
