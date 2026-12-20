'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(base){let a=ptr(base),n=a.add(16).readS32(),d=a.add(4).readPointer(),out=[];if(n<0||n>32768)throw Error('bad array');for(let i=0;i<n;i++){let p=d.add(i*4).readPointer();if(!p.isNull())out.push(p);}return out;}
function call(p,slot,r,args,...v){return nf(p.readPointer().add(slot).readPointer(),r,['pointer',...args])(p,...v);}
let unit,originalType,alternateType,phase=0,start,identity,rounds=0;
let target,origin,hpBefore,shots=[],sequences=new Set(),results=[],fireListener;
function animation(p,index){let t=p.add(0x6c0).readPointer(),table=t.add(0xe3c).readPointer(),entry=table.add(index*36);return {table:table.toString(),index,start:entry.readS32(),frames:entry.add(4).readS32(),facingMultiplier:entry.add(8).readS32()};}
function xyz(p){return [0,4,8].map(o=>p.add(0x9c+o).readS32());}
function move(p,co){let loc=Memory.alloc(12);co.forEach((n,i)=>loc.add(i*4).writeS32(n));let cell=nf('0x565730','pointer',['pointer','pointer'])(ptr('0x87f7e8'),loc);call(p,0x3c8,'void',['pointer'],ptr(0));call(p,0x1f0,'void',['int'],2);call(p,0x480,'void',['pointer','int'],cell,1);}
function startMove(f){origin=xyz(unit);sequences=new Set();shots=[];move(unit,[origin[0]+512,origin[1],origin[2]]);start=f;phase=4;}
function deploy(p){let q=ptr('0xa802c8'),n=q.readS32(),tail=q.add(8).readS32(),ev=Memory.alloc(111),owner=p.add(0x21c).readPointer();if(n>=128)throw Error('queue full');if(owner.isNull())throw Error('test infantry lost its owner before deployment');nf('0x4c65e0','pointer',['pointer','int','uint8','int','int'])(ev,owner.add(0x30).readS32(),9,p.add(0x10).readS32(),52);q.add(12+tail*111).writeByteArray(ev.readByteArray(111));q.add(8).writeS32((tail+1)&127);q.writeS32(n+1);}
Interceptor.attach(ptr('0x55afb0'),{onEnter(){try{let f=ptr('0xa8ed84').readS32();if(f<60||phase===99||phase===3)return;
 if(!phase&&RELOAD){let own=ptr('0xa83d4c').readPointer();unit=list('0xa8ec78').find(p=>p.readPointer().equals(ptr('0x7eb058'))&&p.add(0x21c).readPointer().equals(own)&&p.add(0x6c0).readPointer().add(0x24).readCString()==='SHK');if(!unit)throw Error('saved SHK missing');identity=unit.add(0x10).readS32();deploy(unit);phase=7;start=f;return;}
 if(phase===7&&f>=start+30){let name=unit.add(0x6c0).readPointer().add(0x24).readCString();send({kind:'result',passed:name==='E1'&&unit.add(0x10).readS32()===identity,reloaded:true,type:name,id:identity});phase=3;return;}
 if(unit&&phase>=4&&phase<=5)sequences.add(unit.add(0x6c4).readS32());
 if(target){call(target,0x3c8,'void',['pointer'],ptr(0));call(target,0x1f0,'void',['int'],0);}
 if(!phase){let types=list('0xa8e348');originalType=types.find(t=>t.add(0x24).readCString()==='E1');alternateType=types.find(t=>t.add(0x24).readCString()==='SHK');if(!originalType||!alternateType)throw Error('E1/SHK absent');
 let own=ptr('0xa83d4c').readPointer();
 if(own.isNull())throw Error('no active player house');
 let anchor=list('0xa8ec78').find(p=>p.add(0x21c).readPointer().equals(own)&&p.add(0x81).readU8()===0);
 if(!anchor)throw Error('no active starting unit owned by the player');
 let [x,y,z]=xyz(anchor);
 unit=call(originalType,0x8c,'pointer',['pointer'],own);let loc=Memory.alloc(12),placed=false;
 for(let k=0;k<25;k++){[x+(k%5-2)*256,y+(Math.floor(k/5)-2)*256,z].forEach((n,i)=>loc.add(i*4).writeS32(n));if(call(unit,0xd8,'uint8',['pointer','int'],loc,0)){placed=true;break;}}
 if(!placed||!unit.add(0x21c).readPointer().equals(own))throw Error('could not place infantry at the player start');
 identity=unit.add(0x10).readS32();phase=1;start=f;send({kind:'setup',address:unit.toString(),id:identity,from:'E1',to:'SHK',position:xyz(unit)});return;}
 if(phase===1&&f>=start+30){deploy(unit);start=f;phase=2;return;}
 if(phase===2&&f>=start+30){let t=unit.add(0x6c0).readPointer();rounds++;let expected=rounds%2?alternateType:originalType;if(!t.equals(expected)||unit.add(0x10).readS32()!==identity)throw Error('identity/type mismatch');let w=call(unit,0x3f8,'pointer',['int'],0);send({kind:'converted',round:rounds,address:unit.toString(),id:identity,type:t.add(0x24).readCString(),weapon:w.readPointer().add(0x24).readCString(),flh:[4,8,12].map(o=>w.add(o).readS32()),hp:unit.add(0x6c).readS32(),sequence:unit.add(0x6c4).readS32()});start=f;phase=1;if(rounds===2){startMove(f);}}
 if(phase===4&&f>=start+100){let moved=JSON.stringify(origin)!==JSON.stringify(xyz(unit));if(!moved||!sequences.has(3))throw Error('movement/Walk failed '+Array.from(sequences));let co=xyz(unit);if(!target){let own=unit.add(0x21c).readPointer(),enemy=list('0xa80228').find(h=>!h.equals(own)&&h.add(0x30).readS32()>=0&&h.add(0x30).readS32()<2),tt=list('0xa83ce0').find(t=>t.add(0x24).readCString()==='APOC');if(!enemy||!tt)throw Error('no enemy house or APOC type for the combat fixture');target=call(tt,0x8c,'pointer',['pointer'],enemy);let loc=Memory.alloc(12),placed=false;for(let k=0;k<81;k++){[co[0]+(k%9-4)*256,co[1]+(Math.floor(k/9)-4)*256,co[2]].forEach((n,i)=>loc.add(i*4).writeS32(n));if(call(target,0xd8,'uint8',['pointer','int'],loc,0)){placed=true;break;}}if(!placed)throw Error('target placement failed around '+JSON.stringify(co));fireListener=Interceptor.attach(unit.readPointer().add(0x3cc).readPointer(),{onEnter(args){if(phase===5&&this.context.ecx.equals(unit)){let index=args[1].toInt32(),w=call(unit,0x3f8,'pointer',['int'],index),out=Memory.alloc(12);call(unit,0xb0,'pointer',['pointer','int','int','int','int'],out,index,0,0,0);shots.push({type:unit.add(0x6c0).readPointer().add(0x24).readCString(),weapon:w.readPointer().add(0x24).readCString(),index,sequence:unit.add(0x6c4).readS32(),flh:[4,8,12].map(o=>w.add(o).readS32()),muzzle:[0,4,8].map(o=>out.add(o).readS32())});}}});}
 target.add(0x6c).writeS32(700);hpBefore=target.add(0x6c).readS32();send({kind:'movement',type:unit.add(0x6c0).readPointer().add(0x24).readCString(),origin,position:xyz(unit),sequences:Array.from(sequences),walk:animation(unit,3)});sequences=new Set();call(unit,0x3c8,'void',['pointer'],target);call(unit,0x1f0,'void',['int'],1);start=f;phase=5;return;}
 if(phase===5&&f>=start+180){let name=unit.add(0x6c0).readPointer().add(0x24).readCString(),damage=hpBefore-target.add(0x6c).readS32(),expected=name==='E1'?'M60':'ElectricBolt',passed=damage>0&&damage<700&&shots.length>0&&shots.every(s=>s.weapon===expected&&s.type===name)&&Array.from(sequences).every(s=>s<27||s>31);results.push({type:name,damage,animation:animation(unit,4),shots:shots.slice(),sequences:Array.from(sequences),passed});send({kind:'combat',...results[results.length-1]});if(results.length===2){phase=3;let filename=Memory.allocUtf8String('mobile-deploy-test.sav'),description=Memory.allocUtf16String('Type switch test');let saved=new NativeFunction(ptr('0x67cef0'),'uint8',['pointer','pointer','uint8'],{abi:'fastcall'})(filename,description,0);send({kind:'result',passed:results.every(r=>r.passed)&&!!saved,saved:!!saved,sameObject:unit.add(0x10).readS32()===identity,results});return;}call(unit,0x3c8,'void',['pointer'],ptr(0));deploy(unit);phase=6;start=f;return;}
 if(phase===6&&f>=start+30){if(!unit.add(0x6c0).readPointer().equals(alternateType))throw Error('SHK switch failed');startMove(f);}
 }catch(e){phase=99;send({kind:'error',error:String(e),stack:e.stack});}}});







