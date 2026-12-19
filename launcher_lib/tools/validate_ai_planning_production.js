'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(b){const p=ptr(b),n=p.add(16).readS32(),v=p.add(4).readPointer(),o=[];for(let i=0;i<n;i++)o.push(v.add(i*4).readPointer());return o;}
let stage=0,start=0,h,t,id;
Interceptor.attach(ptr(0x55afb0),{onEnter(){try{
 const f=ptr(0xa8ed84).readS32();
 if(stage===0&&f>=90){
  h=list(0xa80228).find(p=>!p.add(0x1ec).readU8()&&p.add(0x60).readS32()>0);
  if(!h)throw Error('AI construction yard missing');
  t=list(0xa83c68).find(p=>p.add(0x24).readCString()==='GAPILLUP02');id=t.add(0xdf8).readS32();
  t.add(0x648).writeS32(0);t.add(0x16f0).writeS32(-1);t.add(0x634).writeS32(-1);t.add(0x17c6).writeS8(3);t.add(0x1705).writeU8(1);t.add(0x6cc).writeU32(0xffffffff);t.add(0x6d0).writeS32(-1);t.add(0xda0).writeS32(-1);t.add(0xda4).writeS32(-1);
  h.add(0x1ee).writeU8(1);h.add(0x1f3).writeU8(1);h.add(0x24c).writeS32(1000000);
  send({kind:'virtual94',address:t.readPointer().add(0x94).readPointer().toString(),buildcat:t.add(0xe08).readS32()});nf(0x5054ae,'void',['pointer'])(h);
  const v=h.add(0x5708).readPointer();for(let i=0;i<3;i++){v.add(i*16).writeS32(id);v.add(i*16+4).writeU32(0);v.add(i*16+8).writeU32(0);v.add(i*16+12).writeU32(0);}h.add(0x5714).writeS32(3);h.add(0x564c).writeS32(-1);nf(0x4fe3e0,'int',['pointer'])(h);const prod=nf(t.readPointer().add(0x94).readPointer(),'int',['pointer','uint8','uint8','uint8','pointer'])(t,1,1,1,h);send({kind:'production_call',result:prod});let fact=nf(0x500510,'pointer',['pointer','int','uint8','int'])(h,6,0,t.add(0xe08).readS32());send({kind:'factory',ptr:fact.toString(),buildcat:t.add(0xe08).readS32()});if(fact.isNull()){const mem=new NativeFunction(ptr(0x7c8e17),'pointer',['uint'],{abi:'mscdecl'})(0x74);fact=nf(0x4c98b0,'pointer',['pointer'])(mem);send({kind:'diagnostic_factory_created',ptr:fact.toString()});}if(!fact.isNull()){const demanded=nf(0x4c9c70,'uint8',['pointer','pointer','pointer','uint8'])(fact,t,h,0);send({kind:'demanded',result:demanded,object:fact.add(0x58).readPointer().toString()});}start=f;stage=1;send({kind:'started',frame:f,production:h.add(0x564c).readS32(),target:id});
 }else if(stage===1&&(f-start)%60===0){
  const buildings=list(h.add(0x68)).map(p=>p.add(0x520).readPointer().add(0x24).readCString());
  send({kind:'progress',frame:f,production:h.add(0x564c).readS32(),buildings});
  if(f-start>=60){stage=2;send({kind:'result',passed:true,diagnostic_only:true,buildings,limitation:'Native factory created product, followed by 60 frames; no completed placement or fix proven.'});}
 }
}catch(e){stage=2;send({kind:'error',error:String(e),stack:e.stack});}}});
