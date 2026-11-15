'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(b){let p=ptr(b),n=p.add(16).readS32(),v=p.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(v.add(i*4).readPointer());return out;}
function call(u,s,r,args,...v){return nf(u.readPointer().add(s).readPointer(),r,['pointer',...args])(u,...v);}
let hookCalls=[];for(let a of ['0x517fa0','0x4d7330','0x701900','0x5f5390','0x5f5456','0x5f55ee'])Interceptor.attach(ptr(a),{onEnter(){hookCalls.push({site:a,unit:this.context.esi.toString()});}});send({kind:'runtime-image',path:Process.mainModule.path,bytes:['0x5f5456','0x5f55ee','0x55afb0'].map(a=>({a,bytes:Array.from(new Uint8Array(ptr(a).readByteArray(10)))}))});let stage=0,start,u,damage,maximum,results=[];
function hit(n){let d=Memory.alloc(4);d.writeS32(n);let wh=ptr('0x8871e0').readPointer().add(0xfa8).readPointer();call(u,0x16c,'int',['pointer','int','pointer','pointer','uint8','uint8','pointer'],d,0,wh,ptr(0),0,0,ptr(0));return u.add(0x6c).readS32();}
Interceptor.attach(ptr('0x55afb0'),{onEnter(){try{let f=ptr('0xa8ed84').readS32();if(f<90||stage===99||stage===9)return;
if(stage===0){let own=ptr('0xa83d4c').readPointer(),t=list('0xa8e348').find(p=>p.add(0x24).readCString()==='E1');u=call(t,0x8c,'pointer',['pointer'],own);let co=Memory.alloc(12);[10880,31872,208].forEach((v,i)=>co.add(i*4).writeS32(v));let placed=false;for(let k=0;k<81;k++){[10880+(k%9-4)*256,31872+(Math.floor(k/9)-4)*256,208].forEach((v,i)=>co.add(i*4).writeS32(v));if(call(u,0xd8,'uint8',['pointer','int'],co,0)){placed=true;break;}}if(!placed)throw Error('placement failed');maximum=t.add(0xa0).readS32();u.add(0x6c).writeS32(Math.floor(maximum*0.4)+1);start=f;stage=1;send({kind:'setup',maximum,address:u.toString(),vtable:u.readPointer().toString(),damagefn:u.readPointer().add(0x16c).readPointer().toString()});return;}
if(stage===1&&f>start+10){let before=u.add(0x6c).readS32();hit(1);results.push({step:'threshold',before,after:u.add(0x6c).readS32()});start=f;stage=2;return;}
if(stage===2&&f>start+15){let a=list('0xa8e9a8').filter(p=>p.add(0xcc).readPointer().equals(u));send({kind:'shield-animations',debug:Array.from({length:8},(_,i)=>ptr(13189128).add(i*4).readS32()),count:a.length,types:list('0x8b4150').filter(t=>t.add(0x24).readCString()==='WAWSHLD').map(t=>t.toString()),hookCalls:hookCalls.slice(-10),arrays:['0xa83de8','0xa8ec78','0x8b4150'].map(b=>({b,n:ptr(b).add(16).readS32(),found:list(b).some(p=>p.equals(u))}))});if(!a.length)throw Error('shield absent');let before=u.add(0x6c).readS32();hit(30);let after=u.add(0x6c).readS32();results.push({step:'absorption',before,after});if(before!==after)throw Error('absorption failed');let b2=hit(90);results.push({step:'overflow',before:after,after:b2,expected:30});start=f;stage=3;}
if(stage===3&&f>start+300){let a=list('0xa8e9a8').filter(p=>p.add(0xcc).readPointer().equals(u));let hp=u.add(0x6c).readS32();results.push({step:'broken-does-not-regenerate',animations:a.length,hp});send({kind:'result',passed:hp===30&&a.length===0,results});stage=9;}}catch(e){stage=99;send({kind:'error',error:String(e),stack:e.stack});}}});








