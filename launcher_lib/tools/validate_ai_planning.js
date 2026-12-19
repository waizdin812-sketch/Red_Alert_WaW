'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(b){let p=ptr(b),n=p.add(16).readS32(),v=p.add(4).readPointer(),o=[];for(let i=0;i<n;i++)o.push(v.add(i*4).readPointer());return o;}
let done=false;
Interceptor.attach(ptr(0x55afb0),{onEnter(){
 if(done||ptr(0xa8ed84).readS32()<90)return;done=true;
 try{
 const types=list(0xa83c68),h=list(0xa80228).find(h=>!h.add(0x1ec).readU8()&&h.add(0x60).readS32()>0);
 if(!h)throw Error('fixture needs AI construction yard');
 const t=types.find(t=>t.add(0x24).readCString()==='GAPILLUP02');if(!t)throw Error('missing fixture type');
 t.add(0x648).writeS32(0);t.add(0x16f0).writeS32(-1);t.add(0x1705).writeU8(1);t.add(0x6cc).writeU32(0xffffffff);t.add(0x6d0).writeS32(-1);t.add(0xda0).writeS32(-1);t.add(0xda4).writeS32(-1);
 const id=t.add(0xdf8).readS32(),cases=[];
 for(const tech of [1,-1])for(const count of [0,1,2,3,16,127]){
 t.add(0x634).writeS32(tech);t.add(0x17c6).writeS8(count);nf(0x5054ae,'void',['pointer'])(h);
 const n=h.add(0x5714).readS32(),v=h.add(0x5708).readPointer();let matches=0;for(let i=0;i<n;i++)if(v.add(i*16).readS32()===id)matches++;
 const expected=Math.max(1,count);if(matches!==expected)throw Error('plan mismatch '+JSON.stringify({tech,count,matches,expected}));cases.push({tech,count,matches,nodes:n});
 }
 send({kind:'result',passed:true,diagnostic_only:true,cases,limitation:'Generation only. User IE not reproduced; no completed construction or fix proven.'});
 }catch(e){send({kind:'error',error:String(e),stack:e.stack});}
}});
