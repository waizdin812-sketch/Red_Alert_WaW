'use strict';
let once=false, pending=null;
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(base){let a=ptr(base),n=a.add(16).readS32(),d=a.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(d.add(i*4).readPointer());return out;}
function find(base,id){return list(base).find(t=>t.add(0x24).readCString().toLowerCase()===id.toLowerCase());}
function type(p){return nf(p.readPointer().add(0x84).readPointer(),'pointer',['pointer'])(p);}
function createInf(id,house,coords){let t=find('0xa8e348',id);if(!t)throw Error('no infantry '+id);let o=nf(t.readPointer().add(0x8c).readPointer(),'pointer',['pointer','pointer'])(t,house);let loc=Memory.alloc(12);for(let i=0;i<3;i++)loc.add(i*4).writeS32(coords[i]);let ok=nf(o.readPointer().add(0xd8).readPointer(),'uint8',['pointer','pointer','int'])(o,loc,0);if(!ok)throw Error('placement failed '+id);return o;}
function snap(p){return {p:p.toString(),health:p.add(0x6c).readS32(),vet:p.add(0x150).readFloat(),score:p.add(0x21c).readPointer().add(0x54e8).readS32()};}
Interceptor.attach(ptr('0x55afb0'),{onEnter(){
 let frame=ptr('0xa8ed84').readU32();
 if(pending){if(frame<pending.end)return;send({kind:'result',before:pending.before,after:pending.dead?{score:pending.house.add(0x54e8).readS32()}:snap(pending.source),targetStillLive:list('0xa8ec78').some(p=>p.equals(pending.target)),effect:pending.anim.toString()});pending=null;return;}
 if(once||frame<50)return;once=true;
 try{
 let own=ptr('0xa83d4c').readPointer(),enemy=list('0xa80228').find(h=>!h.equals(own)&&h.add(0x30).readS32()>=0&&h.add(0x30).readS32()<2);
 // House array starts A80228 (data +4=A8022C).
 if(!enemy)throw Error('enemy unavailable');
 let source=list('0xa8ec78').find(p=>p.add(0x21c).readPointer().equals(own)&&type(p).add(0x24).readCString()==='AGTNK');
 if(!source)throw Error('source unavailable');
 if(CONFIG.dead){source=createInf('E1',own,[0,4,8].map(o=>source.add(0x9c+o).readS32()+ (o===0?768:0)));} let xyz=[0,4,8].map(o=>source.add(0x9c+o).readS32());xyz[0]+=1280;
 let target=createInf('DOG',enemy,xyz);target.add(0x6c).writeS32(1);
 let animType=find('0x8b4150',CONFIG.animation||'CannonDamage30');if(!animType)throw Error('anim unavailable');
 let alloc=new NativeFunction(ptr('0x7c8e17'),'pointer',['uint'],'mscdecl');let ctor=nf('0x421ea0','pointer',['pointer','pointer','pointer','int','int','int','int','uint8']);
 let loc=Memory.alloc(12);for(let i=0;i<3;i++)loc.add(i*4).writeS32(xyz[i]);
 let ctx=CONFIG.context?ptr(CONFIG.context):Memory.alloc(8);ctx.writeS32(source.add(0x10).readS32());ctx.add(4).writeU32(0xAD000001+own.add(0x30).readU32());
 let before=snap(source),anim;
 if(CONFIG.radiation||CONFIG.weapon){
   ctx.writeU32(0);ctx.add(4).writeU32(0);
   let weapon=find('0x887568',CONFIG.weapon||'RadEruptionWeapon'),wh=weapon.add(0xac).readPointer();
   let bullet=nf('0x466380','pointer',['pointer'])(alloc(0x160));
   let bt=weapon.add(0xa0).readPointer();
   nf('0x4664c0','void',['pointer','pointer','pointer','pointer','int','pointer','int','uint8'])(bullet,bt,target,source,0,wh,0,0);
   bullet.add(0x130).writePointer(weapon);
   if(CONFIG.dead){nf('0x5f65f0','void',['pointer'])(source);}
   nf('0x4690b0','void',['pointer','pointer'])(bullet,loc);
   anim=ptr(0);
   if(CONFIG.radiation){anim=ptr('0xb04bd4').readPointer().readPointer();send({kind:'rad-source',rad:anim.toString(),id:anim.add(0x18).readS32(),token:anim.add(0x21).readU16(),tag:anim.add(0x23).readU8()});}
 } else {anim=ctor(alloc(0x1c8),animType,loc,0,1,0x600,0,0);}
 ctx.writeU32(0);ctx.add(4).writeU32(0);
 if(CONFIG.dead&&!CONFIG.radiation&&!CONFIG.weapon){nf('0x5f65f0','void',['pointer'])(source);}
 pending={source,target,anim,before,dead:CONFIG.dead,house:own,end:frame+70};send({kind:'started',frame,before,target:target.toString(),anim:anim.toString(),type:animType.toString()});
 }catch(e){send({kind:'error',error:String(e),stack:e.stack});}
}});
