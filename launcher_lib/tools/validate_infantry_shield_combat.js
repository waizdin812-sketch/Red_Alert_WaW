"use strict";
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:"thiscall",scheduling:"exclusive",exceptions:"propagate"});
function list(b){let p=ptr(b),n=p.add(16).readS32(),v=p.add(4).readPointer(),out=[];for(let i=0;i<n;i++)out.push(v.add(i*4).readPointer());return out;}
function call(u,s,r,args,...v){return nf(u.readPointer().add(s).readPointer(),r,["pointer",...args])(u,...v);}
function create(t,h,xyz){let u=call(t,0x8c,"pointer",["pointer"],h),co=Memory.alloc(12);for(let k=0;k<81;k++){[xyz[0]+(k%9-4)*256,xyz[1]+(Math.floor(k/9)-4)*256,xyz[2]].forEach((v,i)=>co.add(i*4).writeS32(v));if(call(u,0xd8,"uint8",["pointer","int"],co,0))return u;}throw Error("placement");}
let stage=0,u,v,start,shots=0,hits=[],previous,shieldSeen=false;
Interceptor.attach(ptr("0x55afb0"),{onEnter(){try{let f=ptr("0xa8ed84").readS32();if(f<90||stage===9)return;
if(!stage){let own=ptr("0xa83d4c").readPointer(),enemy=list("0xa80228").find(h=>!h.equals(own)&&h.add(0x30).readS32()>=0&&h.add(0x30).readS32()<2),t=list("0xa8e348").find(x=>x.add(0x24).readCString()==="E1");u=create(t,own,[10880,31872,208]);v=create(t,enemy,[11392,32128,208]);u.add(0x6c).writeS32(51);previous=51;call(u,0x1f0,"void",["int"],5);Interceptor.attach(v.readPointer().add(0x3cc).readPointer(),{onEnter(){if(this.context.ecx.equals(v))shots++;}});call(v,0x1f0,"void",["int"],1);call(v,0x3c8,"void",["pointer"],u);start=f;stage=1;return;}
if(stage===1){call(u,0x1f0,"void",["int"],5);let hp=u.add(0x6c).readS32(),animations=list("0xa8e9a8").filter(a=>a.add(0xcc).readPointer().equals(u)).length;if(animations)shieldSeen=true;if(hp!==previous){hits.push({f,hp,shots,animations});previous=hp;}if(shieldSeen&&hp>0&&hp<30){send({kind:"result",passed:shots>4,shots,hits,shieldSeen});stage=9;}else if(hp<=0||f>start+1200){send({kind:"result",passed:false,shots,hits,shieldSeen});stage=9;}}
}catch(e){stage=9;send({kind:"error",error:String(e),stack:e.stack});}}});
