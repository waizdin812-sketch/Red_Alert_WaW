const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../tools/re_network_fixture.js'),'utf8');
function fixture(role, reject=false, missing=false,transport=false) {
  let frame=59, reads=0, queue=0, scans=0, callback;
  const rows=[],errors=[],calls=[];
  class P {
    constructor(n){this.n=n;}
    add(n){return new P(this.n+n);}
    readU32(){reads++; return 1;}
    readU8(){reads++;return 0;}
    readS32(){reads++;return this.n===0xa802c8?queue:100;}
    readPointer(){reads++;return new P(123);}
    equals(p){return this.n===p.n;}
    isNull(){return this.n===0;}
    toString(){return '0x'+this.n.toString(16);}
  }
  const entries=Array.from({length:missing?0:transport?2:8},(_,i)=>({pointer:new P(1000+i*1000),id:1,vtable:new P(123),
    kind:i===7?'aircraft':'other',typeOffset:0,type:transport?(i===0?'HTNK':'SAPC'):i<6?'HTNK':i===6?'GAAIRC':'ORCA'}));
  const sandbox={CONFIG:{fixtureRequireAircraft:!transport,objectIdOffset:0,
      networkFixture:{role,scenario:transport?'transport':'combat',targets:{pack_target:{va:1},enqueue:{va:2},logic:{va:3}}}},
    hooks:[],frozen:false,at:n=>new P(n),ptr:n=>new P(n),currentFrame:()=>frame,
    mapObjects:{values(){scans++;return entries.values();}},
    NativeFunction:function(p){return p.n===1?()=>{}:(...args)=>{calls.push(args);if(reject)return 0;queue++;return 1;}},
    Memory:{alloc:()=>new P(50000)},Process:{getCurrentThreadId:()=>1},
    Interceptor:{attach(p,cb){callback=cb.onEnter;return {};}},
    guarded:f=>{try{f();}catch(e){errors.push(e.message);}},append:r=>rows.push(r),bytes:()=>'',
    radioSnapshot:()=>({capacity:1,links:['0x0']}),
    damageSnapshot:p=>({type_id_candidate:entries.find(e=>e.pointer.n===p.n).type})};
  vm.runInNewContext(source+';installNetworkFixture();',sandbox);
  callback();assert.equal(scans,0);
  frame=60;callback();const firstReads=reads;
  for(frame=61;frame<1000;frame++)callback();
  assert.equal(reads,firstReads,'Completed/failed fixture must not dereference old objects');
  assert.equal(scans,1,'Observe once, including observers and failed preconditions');
  return {rows,errors,queue,calls};
}
let a=fixture('sender');assert.equal(a.queue,6);assert.equal(a.errors.length,0);
assert.equal(a.rows.filter(r=>r.kind==='fixture-aircraft-observation').length,1);
let b=fixture('observer');assert.equal(b.queue,0);assert.equal(b.errors.length,0);
assert.equal(b.rows.length,1);
let c=fixture('sender',true);assert.equal(c.errors.length,1);assert.equal(c.queue,0);
let d=fixture('sender',false,true);assert.equal(d.errors.length,1);
console.log('four fixture lifecycle scenarios passed');
let t=fixture('sender',false,false,true);assert.equal(t.queue,1);assert.equal(t.errors.length,0);
assert.equal(t.calls[0][0],7);assert.strictEqual(t.calls[0][1],t.calls[0][4]);
let o=fixture('observer',false,false,true);assert.equal(o.queue,0);assert.equal(o.errors.length,0);
console.log('Transport queues Enter with matching target/destination; observer sends none.');
