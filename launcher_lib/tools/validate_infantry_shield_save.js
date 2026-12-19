"use strict";
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:"thiscall",scheduling:"exclusive",exceptions:"propagate"});
function list(b){let p=ptr(b),n=p.add(16).readS32(),v=p.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(v.add(i*4).readPointer());return out;}
function call(u,s,r,args,...v){return nf(u.readPointer().add(s).readPointer(),r,["pointer",...args])(u,...v);}
let stage=0,u,start;
function hit(n){let d=Memory.alloc(4);d.writeS32(n);let wh=ptr("0x8871e0").readPointer().add(0xfa8).readPointer();call(u,0x16c,"int",["pointer","int","pointer","pointer","uint8","uint8","pointer"],d,0,wh,ptr(0),0,0,ptr(0));return u.add(0x6c).readS32();}
Interceptor.attach(ptr("0x55afb0"),{onEnter(){try{let f=ptr("0xa8ed84").readS32();if(f<90||stage===9)return;
if(!stage&&RELOAD){u=list("0xa83de8").find(x=>x.add(0x6c).readS32()===50);if(!u)throw Error("saved shield infantry absent");start=f;stage=2;return;}
if(!stage){let t=list("0xa8e348").find(x=>x.add(0x24).readCString()==="E1");u=call(t,0x8c,"pointer",["pointer"],ptr("0xa83d4c").readPointer());let co=Memory.alloc(12);[10880,31872,208].forEach((v,i)=>co.add(i*4).writeS32(v));if(!call(u,0xd8,"uint8",["pointer","int"],co,0))throw Error("placement");u.add(0x6c).writeS32(51);hit(1);start=f;stage=1;return;}
if(stage===1&&f>start+30){hit(30);let name=Memory.allocUtf8String("infantry-shield-test.sav"),desc=Memory.allocUtf16String("Shield save test");let ok=new NativeFunction(ptr("0x67cef0"),"uint8",["pointer","pointer","uint8"],{abi:"fastcall",scheduling:"exclusive"})(name,desc,0);send({kind:"result",passed:!!ok&&u.add(0x6c).readS32()===50,saved:!!ok});stage=9;}
if(stage===2&&f>start+30){let before=u.add(0x6c).readS32();hit(60);let after60=u.add(0x6c).readS32();hit(20);let after80=u.add(0x6c).readS32();send({kind:"result",passed:before===50&&after60===50&&after80===40,before,after60,after80});stage=9;}
}catch(e){stage=9;send({kind:"error",error:String(e),stack:e.stack});}}});
