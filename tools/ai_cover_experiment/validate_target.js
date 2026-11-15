'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(base){let a=ptr(base),n=a.add(16).readS32(),d=a.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(d.add(i*4).readPointer());return out;}
function find(base,id){return list(base).find(t=>t.add(0x24).readCString()===id);}
function type(p){return nf(p.readPointer().add(0x84).readPointer(),'pointer',['pointer'])(p);}
function xyz(p){return [0,4,8].map(o=>p.add(0x9c+o).readS32());}
function mission(p,m){nf(p.readPointer().add(0x1f0).readPointer(),'void',['pointer','int'])(p,m);}
function attack(p,t){mission(p,1);nf(p.readPointer().add(0x3c8).readPointer(),'void',['pointer','pointer'])(p,t);nf(p.readPointer().add(0x480).readPointer(),'void',['pointer','pointer','int'])(p,t,1);}
function create(t,h,co){let u=nf(t.readPointer().add(0x8c).readPointer(),'pointer',['pointer','pointer'])(t,h),loc=Memory.alloc(12);for(let k=0;k<81;k++){const dx=k?((k-1)%9-4)*256:0,dy=k?(Math.floor((k-1)/9)-4)*256:0;[co[0]+dx,co[1]+dy,co[2]].forEach((v,i)=>loc.add(i*4).writeS32(v));if(nf(u.readPointer().add(0xd8).readPointer(),'uint8',['pointer','pointer','int'])(u,loc,0))return u;}throw Error('placement failed '+co);}
let unitIDs=[],towerIDs=[],fvID,plantIDs=[];
function current(id){return list('0xa8ec78').find(p=>p.add(0x10).readS32()===id&&p.add(0x90).readU8()&&p.add(0x6c).readS32()>0);}
function hp(id){let p=current(id);return p?p.add(0x6c).readS32():0;}
let phase=0,start=0,units=[],towers=[],plants=[],fv,fullhp,switches=[],firstDamage=null,firstTowerDamage=null,towerHP=[];
Interceptor.attach(ptr('0x55afb0'),{onEnter(){try{
 const f=ptr('0xa8ed84').readS32();if(f<60)return;
 if(!phase){
  let own=ptr('0xa83d4c').readPointer(),enemy=list('0xa80228').find(h=>!h.equals(own)&&h.add(0x30).readS32()<2&&h.add(0x30).readS32()>=0);
  if(!enemy)throw Error('no enemy');enemy.add(0x1ec).writeU8(0);enemy.add(0x1ed).writeU8(0);
  let anchor=list('0xa8ec78').find(p=>p.add(0x21c).readPointer().equals(own)&&type(p).add(0x24).readCString()==='AGTNK');
  if(!anchor)throw Error('no anchor');let co=[10880,31872,208];
  // Remove starting vehicles from this isolated fixture, including MCVs and
  // Grizzlies. Snapshot first: UnInit mutates the global object array.
  const initialVehicles=list('0xa8ec78').filter(p=>p.readPointer().equals(ptr('0x7f5c70')));
  for(const p of initialVehicles)nf('0x5f65f0','void',['pointer'])(p);
  fv=create(find('0xa83ce0','FV'),own,[co[0],co[1]+1024,co[2]]);
  for(let j=0;j<2;j++)towers.push(create(find('0xa83c68','ATESLA'),own,[co[0]+2048,co[1]+1024+j*768,co[2]]));
  // Real power plants supply the defenses; never disable tower weapons.
  for(let j=0;j<3;j++){
   const t=find('0xa83c68','GAPOWR'),p=nf(t.readPointer().add(0x8c).readPointer(),'pointer',['pointer','pointer'])(t,own);
   let placed=false;
   for(let k=0;k<80&&!placed;k++){let loc=Memory.alloc(12);[co[0]+3072+(k%8)*768,co[1]-1024-Math.floor(k/8)*768,co[2]].forEach((v,i)=>loc.add(i*4).writeS32(v));placed=!!nf(p.readPointer().add(0xd8).readPointer(),'uint8',['pointer','pointer','int'])(p,loc,0);}
   if(!placed)throw Error('no power plant placement');plants.push(p);
  }
  nf('0x508c30','void',['pointer'])(own);
  towers.forEach(p=>nf('0x452260','void',['pointer'])(p));
  towerHP=towers.map(p=>p.add(0x6c).readS32());
  for(let j=0;j<4;j++){let u=create(find('0xa83ce0','SREF'),enemy,[co[0]-4096-(j%2)*256,co[1]+1024+Math.floor(j/2)*256,co[2]]);units.push(u);attack(u,fv);}
  unitIDs=units.map(p=>p.add(0x10).readS32());towerIDs=towers.map(p=>p.add(0x10).readS32());plantIDs=plants.map(p=>p.add(0x10).readS32());fvID=fv.add(0x10).readS32();
  fullhp=units.map(u=>u.add(0x6c).readS32());
  // First establish pursuit, then issue a normal move behind the towers.
  start=f;phase=1;send({kind:'setup',frame:f,tanks:units.map(xyz),fv:xyz(fv),towers:towers.map(xyz),powerPlants:plants.map(xyz),fullhp,removedStartingVehicles:initialVehicles.length});return;
 }
 if(phase===1&&f>=start+3){
  let co=xyz(towers[0]),loc=Memory.alloc(12);[co[0]+2560,co[1],co[2]].forEach((v,i)=>loc.add(i*4).writeS32(v));
  let cell=nf('0x565730','pointer',['pointer','pointer'])(ptr('0x87f7e8'),loc);nf(fv.readPointer().add(0x3c8).readPointer(),'void',['pointer','pointer'])(fv,ptr(0));nf(fv.readPointer().add(0x1e8).readPointer(),'uint8',['pointer','int','uint8'])(fv,2,1);nf(fv.readPointer().add(0x480).readPointer(),'void',['pointer','pointer','int'])(fv,cell,1);phase=2;
 }
 if(phase>=2&&phase<4){
  // Let native attack missions advance; reissuing every frame resets their state.
  if(firstTowerDamage===null&&towerIDs.some((id,i)=>hp(id)<towerHP[i])){firstTowerDamage=f;send({kind:'tower-damaged',frame:f,hp:towerIDs.map(hp)});}
  unitIDs.forEach((id,i)=>{let u=current(id);if(hp(id)<fullhp[i]&&firstDamage===null)firstDamage=f;if(u){let t=u.add(0x2b4).readPointer();if(towerIDs.some(id=>{let v=current(id);return v&&v.equals(t);})&&!switches.some(s=>s.i===i))switches.push({i,frame:f,hp:hp(id)});}});
  if((f-start)%120===0)send({kind:'sample',frame:f,fvHP:hp(fvID),tankHP:unitIDs.map(hp),towerHP:towerIDs.map(hp),positions:unitIDs.map(id=>{let p=current(id);return p?xyz(p):null;}),kite:Array.from({length:8},(_,i)=>ptr(CONFIG.kite_stats).add(i*4).readS32()),stats:Array.from({length:8},(_,i)=>ptr(CONFIG.target_stats).add(i*4).readS32())});
  if(f>=start+3000||hp(fvID)<=0){let stats=Array.from({length:8},(_,i)=>ptr(CONFIG.target_stats).add(i*4).readS32());send({kind:'result',frame:f,switches,firstDamage,firstTowerDamage,fvHP:hp(fvID),towersDestroyed:towerIDs.every(id=>hp(id)<=0),stats,passed:switches.length>0&&firstTowerDamage!==null&&stats[1]>0&&stats[5]>0&&hp(fvID)<=0&&towerIDs.every(id=>hp(id)<=0)&&(firstDamage===null||switches[0].frame<firstDamage)});phase=4;}
 }
 }catch(e){if(phase!==99){phase=99;send({kind:'error',error:String(e),stack:e.stack});}}}});
