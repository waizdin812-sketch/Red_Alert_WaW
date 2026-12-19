const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../tools/re_production_fixture.js'),'utf8');
function runtime(role='sender',count=0,tail=0,stressCycles=0){
 const memory=new Map(),writes=[],rows=[],native=[],hooks=[];let frame=60,next=0x200000;
 class P{
  constructor(n){this.n=n;}add(n){return new P(this.n+n);}isNull(){return this.n===0;}
  equals(p){return this.n===p.n;}toString(){return '0x'+this.n.toString(16);}
  readByteArray(n){return Uint8Array.from({length:n},(_,i)=>memory.get(this.n+i)||0).buffer;}
  readU8(){return memory.get(this.n)||0;}readU32(){return new DataView(this.readByteArray(4)).getUint32(0,true);}
  readS32(){return this.readU32()|0;}readPointer(){return new P(this.readU32());}
  writeByteArray(bytes){const a=new Uint8Array(bytes);a.forEach((v,i)=>memory.set(this.n+i,v));writes.push({at:this.n,size:a.length});}
  writeU32(n){const a=new ArrayBuffer(4);new DataView(a).setUint32(0,n,true);this.writeByteArray(a);}
  writeS32(n){this.writeU32(n>>>0);}
 }
 const p=n=>new P(n),write=(n,v)=>p(n).writeU32(v);
 function vector(address,items){const base=next;next+=0x1000;write(address+4,base);write(address+8,items.length);write(address+16,items.length);items.forEach((v,i)=>write(base+i*4,v));}
 const house=0x10000,mcv=0x11000,unitType=0x12000,yard=0x13000,yardType=0x14000,powerType=0x15000;
 const names=new Map([[unitType+0x24,'AMCV'],[yardType+0x24,'GACNST'],[powerType+0x24,'GAPOWR']]);
 write(0xa83d4c,house);write(house+0x30,0);write(mcv+0x21c,house);write(mcv+0x6c4,unitType);
 write(mcv+0x10,101);write(mcv+0x90,1);write(yard+0x21c,house);write(yard+0x520,yardType);
 vector(0x8b4108,[mcv]);vector(0xa8eb40,[]);vector(0xa83e30,[]);vector(0xa83c68,[powerType]);
 write(0xa802c8,count);write(0xa802d0,tail);write(0x7e1530,77);writes.length=0;
 function NativeFunction(address,ret,args,options){
  assert.equal(options.scheduling,'exclusive');
  return (...a)=>{native.push({address:address.n,args:a});
   if(address.n===77)return 12345;
   if(address.n===4){a[0].writeU32(101);a[0].add(4).writeU32(52);return a[0];}
   const [event,owner,type]=a;event.writeByteArray(new Uint8Array(111).buffer);
   memory.set(event.n,type);memory.set(event.n+2,owner);event.add(3).writeU32(frame);
   if(address.n===1){event.add(7).writeS32(a[3]);memory.set(event.n+11,a[4]);}
   if(address.n===2){event.add(7).writeS32(a[3]);event.add(11).writeS32(a[4]);event.add(15).writeS32(a[5]);}
   return event;};
 }
 const cfg={role,stressCycles,scope:'mock test',targets:{target_constructor:{va:1},production_constructor:{va:2},
  placement_constructor:{va:3},pack_target:{va:4},logic:{va:5}}};
 const sandbox={CONFIG:{productionFixture:cfg},NativeFunction,Memory:{alloc:n=>{const address=next;next+=n+16;return p(address);}},
  hooks,Interceptor:{attach:(address,callback)=>{hooks.push(callback);return {}; }},frozen:false,at:p,currentFrame:()=>frame,
  boundedAscii:address=>names.get(address.n)||'',bytes:(address,n)=>Buffer.from(address.readByteArray(n)).toString('hex'),
  productionIdentity:()=>({candidate_id:102}),productionSnapshot:()=>({}),
  append:row=>{row.seq=rows.length+1;rows.push(row);}};
 vm.runInNewContext(source+';installProductionFixture();',sandbox);
 return {rows,native,writes,memory,p,sandbox,tick:n=>{frame=n;hooks[0].onEnter();},
  yard:()=>vector(0xa8eb40,[yard]),duplicate:()=>vector(0x8b4108,[mcv,mcv])};
}
let r=runtime('observer');r.tick(60);r.tick(300);
assert.equal(r.writes.length,0);assert.equal(r.native.length,0);
assert.equal(r.rows.filter(x=>x.kind==='fixture-intervention').length,0);
r=runtime('sender',0,127);r.tick(60);r.tick(60);
assert.equal(r.p(0xa802c8).readS32(),1);assert.equal(r.p(0xa802d0).readS32(),0);
assert.equal(r.p(0xa802d4+127*111).readU8(),9);
assert.equal(r.p(0xa802d4+127*111+7).readU32(),101);
assert.equal(r.rows.filter(x=>x.kind==='fixture-intervention').length,1);
r.yard();r.tick(99);[219,264,294,329,389].forEach(n=>r.tick(n));
assert.deepEqual(r.rows.filter(x=>x.kind==='fixture-intervention').map(x=>x.label),
 ['deploy-mcv','produce','suspend','resume','abandon','produce-again']);
assert.deepEqual(r.native.filter(x=>x.address===2).map(x=>x.args.slice(1)),
 [[0,14,6,0,0],[0,15,6,0,0],[0,14,6,0,0],[0,16,6,0,0],[0,14,6,0,0]]);
for(const [count,tail] of [[128,0],[0,128],[-1,0],[0,-1]]){
 r=runtime('sender',count,tail);r.tick(60);r.tick(61);
 assert.equal(r.p(0xa802c8).readS32(),count);assert.equal(r.p(0xa802d0).readS32(),tail);
 assert.equal(r.rows.filter(x=>x.kind==='fixture-error').length,1);
 assert.equal(r.writes.some(x=>x.at>=0xa802c8&&x.at<0xa83c54),false);
}
r=runtime();r.duplicate();r.writes.length=0;r.tick(60);
assert.equal(r.rows.filter(x=>x.kind==='fixture-error').length,1);assert.equal(r.native.length,0);
r=runtime();r.sandbox.frozen=true;r.tick(60);assert.equal(r.rows.length,0);
r=runtime('sender',0,0,16);r.tick(60);r.yard();r.tick(99);
[219,264,294,329].forEach(n=>r.tick(n));
for(let i=0;i<16;i++){r.tick(389+i*4);r.tick(391+i*4);}
r.tick(453);
assert.equal(r.rows.filter(x=>x.kind==='fixture-intervention').length,38);
assert.equal(r.rows.filter(x=>x.label&&x.label.startsWith('stress-abandon-')).length,16);
assert.equal(r.rows.at(-1).label,'produce-again');
console.log('Production fixture: observer read-only, exact request arguments, stress schedule, queue wrap/refusal, unique MCV and frozen guards passed.');
