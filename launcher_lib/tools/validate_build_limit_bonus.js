'use strict';
const nf=(a,r,args)=>new NativeFunction(ptr(a),r,args,{abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
function list(b){const p=ptr(b),n=p.add(16).readS32(),v=p.add(4).readPointer(),o=[];for(let i=0;i<n;i++)o.push(v.add(i*4).readPointer());return o;}
function call(u,s,r,args,...v){return nf(u.readPointer().add(s).readPointer(),r,['pointer',...args])(u,...v);}
function create(t,h,dx){const u=call(t,0x8c,'pointer',['pointer'],h),co=Memory.alloc(12);for(let k=0;k<150;k++){[10880+dx+(k%15)*256,31872+Math.floor(k/15)*256,208].forEach((v,i)=>co.add(i*4).writeS32(v));if(call(u,0xd8,'uint8',['pointer','int'],co,0))return u;}throw Error('placement failed');}
let done=false;
Interceptor.attach(ptr(0x55afb0),{onEnter(){if(done||ptr(0xa8ed84).readS32()<90)return;done=true;try{
 const h=ptr(0xa83d4c).readPointer(),other=list(0xa80228).find(x=>!x.equals(h)),t=list(0xa8e348).find(x=>x.add(0x24).readCString()==='TANY'),bt=list(0xa83c68).find(x=>x.add(0x24).readCString()==='GAPOWR');
 const rows=[];const can=()=>nf(0x4f7870,'int',['pointer','pointer','uint8','uint8'])(h,t,1,0),reached=()=>nf(0x50b370,'uint8',['pointer','pointer'])(h,t);
 const check=(name,allowed)=>{const a=can(),b=reached();rows.push({name,can:a,reached:b});if((a>0)!==allowed||Boolean(b)===allowed)throw Error(name+' '+a+'/'+b);};
 check('zero units',true);create(t,h,0);check('one unit, no bonus',false);
 const building=create(bt,h,768);call(building,0x1ec,'int',['int','uint8'],0,1);
 send({kind:'building',owner:building.add(0x21c).readPointer().toString(),house:h.toString(),alive:building.add(0x90).readU8(),limbo:building.add(0x81).readU8(),health:building.add(0x6c).readS32(),mission:building.add(0xac).readS32(),count:h.add(0x78).readS32()});call(building,0x1f0,'void',['int'],0);check('one unit, bonus +2',true);create(t,h,1536);check('two units',true);create(t,h,2048);check('three units',false);const second=create(bt,h,2816);call(second,0x1f0,'void',['int'],0);check('two bonus buildings, cap five',true);call(second,0xd4,'uint8',[]);check('second building removed, cap three',false);
 const ownerOther=nf(0x4f7870,'int',['pointer','pointer','uint8','uint8'])(other,t,1,0);if(ownerOther<=0)throw Error('other house unexpectedly blocked');
 call(building,0xd4,'uint8',[]);check('bonus building removed',false);
 send({kind:'result',passed:true,rows,otherHouseCanBuild:ownerOther,baseLimit:t.add(0x3b8).readS32()});
}catch(e){send({kind:'error',error:String(e),stack:e.stack});}}});
