"use strict";
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:"thiscall",scheduling:"exclusive",exceptions:"propagate"});
function list(b){let p=ptr(b),n=p.add(16).readS32(),v=p.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(v.add(i*4).readPointer());return out;}
function call(u,s,r,args,...v){return nf(u.readPointer().add(s).readPointer(),r,["pointer",...args])(u,...v);}
let stage=0,u,start;
Interceptor.attach(ptr("0x55afb0"),{onEnter(){try{let f=ptr("0xa8ed84").readS32();if(f<90||stage===9)return;
if(!stage){let t=list("0xa8e348").find(x=>x.add(0x24).readCString()==="E1");u=call(t,0x8c,"pointer",["pointer"],ptr("0xa83d4c").readPointer());let co=Memory.alloc(12);[10880,31872,208].forEach((v,i)=>co.add(i*4).writeS32(v));if(!call(u,0xd8,"uint8",["pointer","int"],co,0))throw Error("placement");u.add(0x6c).writeS32(50);call(u,0x1f0,"void",["int"],5);nf("0x6d2420","void",["pointer","pointer","int"])(ptr("0x887324").readPointer(),co,0);start=f;stage=1;send({kind:"visual-ready",unit:u.toString(),coords:[10880,31872,208]});return;}
if(stage===1&&f>start+1400){let a=list("0xa8e9a8").filter(x=>x.add(0xcc).readPointer().equals(u));send({kind:"result",passed:a.length===1&&u.add(0x6c).readS32()===50,animations:a.length,frames:f-start});stage=9;}
}catch(e){stage=9;send({kind:"error",error:String(e),stack:e.stack});}}});
