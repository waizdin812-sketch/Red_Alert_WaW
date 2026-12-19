'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(base){let a=ptr(base),n=a.add(16).readS32(),d=a.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(d.add(i*4).readPointer());return out;}
function xyz(p){return [0,4,8].map(o=>p.add(0x9c+o).readS32());}
function call(p,slot,r,args,...values){return nf(p.readPointer().add(slot).readPointer(),r,['pointer',...args])(p,...values);}
function mission(p,m){call(p,0x1f0,'void',['int'],m);}
function muzzle(p,index){let out=Memory.alloc(12);call(p,0xb0,'pointer',['pointer','int','int','int','int'],out,index,0,0,0);return [0,4,8].map(o=>out.add(o).readS32());}
function checksum(p){let s=Memory.alloc(16);s.writeByteArray(new Uint8Array(16));call(p,0x34,'void',['pointer'],s);return Array.from(new Uint8Array(s.readByteArray(16)));}
function deployEvent(p){let q=ptr('0xa802c8'),n=q.readS32(),tail=q.add(8).readS32();if(n>=128)throw Error('event queue full');let ev=Memory.alloc(111),owner=p.add(0x21c).readPointer();nf('0x4c65e0','pointer',['pointer','int','uint8','int','int'])(ev,owner.add(0x30).readS32(),9,p.add(0x10).readS32(),52);q.add(12+tail*111).writeByteArray(ev.readByteArray(111));q.add(8).writeS32((tail+1)&127);q.writeS32(n+1);}
function create(t,h,co){let u=call(t,0x8c,'pointer',['pointer'],h),loc=Memory.alloc(12);for(let k=0;k<81;k++){[co[0]+(k?((k-1)%9-4)*256:0),co[1]+(k?(Math.floor((k-1)/9)-4)*256:0),co[2]].forEach((v,i)=>loc.add(i*4).writeS32(v));if(call(u,0xd8,'uint8',['pointer','int'],loc,0))return u;}throw Error('placement failed');}
function move(u,co){let loc=Memory.alloc(12);co.forEach((v,i)=>loc.add(i*4).writeS32(v));let c=nf('0x565730','pointer',['pointer','pointer'])(ptr('0x87f7e8'),loc);call(u,0x3c8,'void',['pointer'],ptr(0));mission(u,2);call(u,0x480,'void',['pointer','int'],c,1);}
let stage=0,start,u,v,origin,moved=false,mode0,mode1,secondaryDamage=false,primaryDamage=false,hp0,shots=[],toggles=0;
let invalidSequences=[],fireListener;
const SAVENAME=Memory.allocUtf8String('mobile-deploy-test.sav'), SAVEDESC=Memory.allocUtf16String('Mobile infantry test');
send({kind:'hooks',sites:['0x517abc','0x5218e0','0x51f6e0','0x51d6f0'].map(a=>({a,bytes:Array.from(new Uint8Array(ptr(a).readByteArray(10)))}))});
Interceptor.attach(ptr('0x55afb0'),{onEnter(){try{let f=ptr('0xa8ed84').readS32();if(f<60)return;
 if(stage===4||stage===99)return;
 if(!stage&&RELOAD){let found=list('0xa8ec78').filter(p=>p.readPointer().equals(ptr('0x7eb058'))&&p.add(0x6ec).readU32()===0x57445001);if(!found.length)throw Error('saved secondary mode missing');u=found[0];mode0=u.add(0x6ec).readU32()&1;deployEvent(u);start=f;stage=5;send({kind:'reload',units:found.map(p=>({id:p.add(0x10).readS32(),mode:p.add(0x6ec).readU32(),sequence:p.add(0x6c4).readS32()}))});return;}
 if(!stage){let own=ptr('0xa83d4c').readPointer(),enemy=list('0xa80228').find(h=>!h.equals(own)&&h.add(0x30).readS32()>=0&&h.add(0x30).readS32()<2);
 let types=list('0xa8e348');
 let co=[10880,31872,208];
 let infantryType=types.find(t=>t.add(0x24).readCString()==='E1');if(!infantryType)throw Error('no E1 type');
 let tankType=list('0xa83ce0').find(t=>t.add(0x24).readCString()==='APOC');
 u=create(infantryType,own,co);v=create(tankType,enemy,[co[0]+512,co[1]+768,co[2]]);mission(v,0);
 fireListener=Interceptor.attach(u.readPointer().add(0x3cc).readPointer(),{onEnter(args){if(this.context.ecx.equals(u)){let index=args[1].toInt32();shots.push({frame:ptr('0xa8ed84').readS32(),index,mode:u.add(0x6ec).readU32()&1,sequence:u.add(0x6c4).readS32(),muzzle:muzzle(u,index)});}}});
 send({kind:'muzzle',weapons:[0,1].map(i=>{let w=call(u,0x3f8,'pointer',['int'],i);return {index:i,name:w.readPointer().add(0x24).readCString(),flh:[4,8,12].map(o=>w.add(o).readS32()),world:muzzle(u,i)};})});
 hp0=v.add(0x6c).readS32();mode0=call(u,0x2e4,'int',['pointer'],v);let c0=checksum(u);call(u,0x23c,'int',[]);mode1=call(u,0x2e4,'int',['pointer'],v);let c1=checksum(u);origin=xyz(u);move(u,[co[0]+768,co[1],co[2]]);start=f;stage=1;send({kind:'setup',frame:f,mode0,mode1,crc0:c0,crc1:c1,field:u.add(0x6ec).readU32(),origin});return;}
 if(stage===5&&f>=start+40){let mode=u.add(0x6ec).readU32()&1,expected=toggles%2;if(mode!==expected)throw Error('event toggle mismatch '+toggles+' '+mode);toggles++;if(toggles<12){deployEvent(u);start=f;return;}send({kind:'result',passed:true,reloaded:true,eventToggle:true,toggles,mode,sequence:u.add(0x6c4).readS32()});stage=4;return;}
 if(stage===5)return;
 let seq=u.add(0x6c4).readS32();if(seq>=27&&seq<=31&&invalidSequences.length<10)invalidSequences.push({frame:f,seq});
 mission(v,0);
 if(stage===1&&f>=start+100){moved=JSON.stringify(origin)!==JSON.stringify(xyz(u));mission(u,1);call(u,0x3c8,'void',['pointer'],v);start=f;stage=2;send({kind:'moved',moved,position:xyz(u),mode:call(u,0x2e4,'int',['pointer'],v),sequence:u.add(0x6c4).readS32()});}
 if(stage===2&&f>=start+180){secondaryDamage=v.add(0x6c).readS32()<hp0;hp0=v.add(0x6c).readS32();call(u,0x23c,'int',[]);mission(u,1);call(u,0x3c8,'void',['pointer'],v);start=f;stage=3;send({kind:'secondary',secondaryDamage,hp:hp0,mode:call(u,0x2e4,'int',['pointer'],v)});}
 if(stage===3&&f>=start+180){primaryDamage=v.add(0x6c).readS32()<hp0;mission(u,5);call(u,0x3c8,'void',['pointer'],ptr(0));call(u,0x23c,'int',[]);let saved=new NativeFunction(ptr('0x67cef0'),'uint8',['pointer','pointer','uint8'],{abi:'fastcall',scheduling:'exclusive'})(SAVENAME,SAVEDESC,0);send({kind:'result',passed:mode0===0&&mode1===1&&moved&&secondaryDamage&&primaryDamage&&!!saved&&shots.some(s=>s.index===0)&&shots.some(s=>s.index===1)&&shots.every(s=>s.index===s.mode)&&invalidSequences.length===0,shots,invalidSequences,mode0,mode1,moved,secondaryDamage,primaryDamage,saved:!!saved,sequence:u.add(0x6c4).readS32(),hp:v.add(0x6c).readS32()});stage=4;}
 }catch(e){if(stage!==99){stage=99;send({kind:'error',error:String(e),stack:e.stack});}}}});


