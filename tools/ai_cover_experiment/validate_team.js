'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(base){let a=ptr(base),n=a.add(16).readS32(),d=a.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(d.add(i*4).readPointer());return out;}
function find(base,id){return list(base).find(t=>t.add(0x24).readCString()===id);}
function type(p){return nf(p.readPointer().add(0x84).readPointer(),'pointer',['pointer'])(p);}
function xyz(p){return [0,4,8].map(o=>p.add(0x9c+o).readS32());}
function attack(p,t){nf(p.readPointer().add(0x3c8).readPointer(),'void',['pointer','pointer'])(p,t);nf(p.readPointer().add(0x1f0).readPointer(),'void',['pointer','int'])(p,1);}
function create(t,h,co){let u=nf(t.readPointer().add(0x8c).readPointer(),'pointer',['pointer','pointer'])(t,h),loc=Memory.alloc(12);co.forEach((v,i)=>loc.add(i*4).writeS32(v));if(!nf(u.readPointer().add(0xd8).readPointer(),'uint8',['pointer','pointer','int'])(u,loc,0))throw Error('placement failed '+co);return u;}
let phase=0,start=0,units=[],target,before,teamRef,retreatObserved=false,initialDistance;
Interceptor.attach(ptr('0x55afb0'),{onEnter(){try{
 const f=ptr('0xa8ed84').readS32();if(f<60)return;
 if(target){nf(target.readPointer().add(0x3c8).readPointer(),'void',['pointer','pointer'])(target,ptr(0));nf(target.readPointer().add(0x1f0).readPointer(),'void',['pointer','int'])(target,0);}
 if(!phase){
  let own=ptr('0xa83d4c').readPointer(),enemy=list('0xa80228').find(h=>!h.equals(own)&&h.add(0x30).readS32()<2&&h.add(0x30).readS32()>=0);if(!enemy)throw Error('no enemy');
  let uk=find('0xa83c98','Ukraine');enemy.add(0x34).writePointer(uk);enemy.add(0x1ec).writeU8(0);enemy.add(0x1ed).writeU8(0);
  target=list('0xa8ec78').find(p=>p.add(0x21c).readPointer().equals(own)&&type(p).add(0x24).readCString()==='AGTNK');if(!target)throw Error('no source');
  let co=xyz(target),apoc=find('0xa83ce0','APOC');
  const tt2=find('0xa8eca0','WAWUK50T');
  const team=nf('0x6f09c0','pointer',['pointer','pointer'])(tt2,enemy);
  if(team.isNull())throw Error('no native team');
  teamRef=team;
  for(let i=0;i<50;i++){let u=create(apoc,enemy,[co[0]+768+(i%10)*256,co[1]+(Math.floor(i/10)-2)*256,co[2]]);units.push(u);if(!nf('0x6ea500','uint8',['pointer','pointer','uint8'])(team,u,1))throw Error('native team attachment failed');attack(u,target);}
  send({kind:'native-team',members:team.add(0x48).readS32()});
  target.add(0x6c).writeS32(30000);start=f;phase=1;let tf=find('0xa8e8d0','WAWUK50F'),tt=find('0xa8eca0','WAWUK50T');let fields={};for(let o=0xc0;o<=0xf0;o+=4){let p=tt.add(o).readPointer();try{fields[o.toString(16)]=[p.toString(),p.add(0x24).readCString()];}catch(e){fields[o.toString(16)]=p.toString();}}send({kind:'setup',frame:f,unitCount:units.length,enemy:enemy.toString(),taskforce:tf.toString(),fields,amount:tf.add(0xa4).readS32(),type:tf.add(0xa8).readPointer().add(0x24).readCString()});return;
 }
 if(phase===1&&f>=start+10){units[0].add(0x6c).writeS32(250);before=xyz(units[0]);initialDistance=Math.hypot(before[0]-xyz(target)[0],before[1]-xyz(target)[1]);attack(units[0],target);start=f;phase=2;}
 if(phase===2&&f>=start+100){let stats=Array.from({length:8},(_,i)=>ptr(CONFIG.stats).add(i*4).readS32()),after=xyz(units[0]);retreatObserved=stats[1]>0&&units[0].add(0x5d4).readPointer().isNull()&&units[0].add(0xac).readS32()===2&&(after[0]!==before[0]||after[1]!==before[1]);send({kind:'movement',frame:f,stats,before,after,retreatObserved,mission:units[0].add(0xac).readS32(),coverMissions:units.slice(1).map(u=>u.add(0xac).readS32())});phase=3;before=after;}
 if(phase===3&&f>=start+180){let stats=Array.from({length:8},(_,i)=>ptr(CONFIG.stats).add(i*4).readS32()),rejoined=units[0].add(0x5d4).readPointer().equals(teamRef),mission=units[0].add(0xac).readS32();send({kind:'result',frame:f,stats,rejoined,unitCount:units.length,passed:retreatObserved&&(rejoined||mission===15||mission===1)&&stats[2]>0,mission});phase=4;}
 }catch(e){if(phase!==99){phase=99;send({kind:'error',error:String(e),stack:e.stack});}}}});

