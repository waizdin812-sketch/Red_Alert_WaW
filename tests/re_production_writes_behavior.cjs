const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../tools/re_production_writes.js'),'utf8');
const memory=new Map(),callbacks=new Map(),rows=[],errors=[];let allowReads=true,thread=1;
class P{
 constructor(n){this.n=n;}add(n){return new P(this.n+n);}isNull(){return !this.n;}equals(p){return p.n===this.n;}
 toString(){return '0x'+this.n.toString(16);}toUInt32(){return this.n>>>0;}
 readU32(){assert(allowReads,'must not read released/uninitialized object');return (memory.get(this.n)||0)>>>0;}
 readU8(){return this.readU32()&255;}
}
const p=n=>new P(n),factory=0x10000,call={seq:100,p:p(factory),name:'DemandProduction'};
const fields=[{name:'balance',offset:0x60,width:4,source:'eax',subtract:'edi'},
 {name:'manual',offset:0x71,width:1,source:'ebx'}];
const sandbox={CONFIG:{productionLifetimes:[{va:1,name:'constructor'},{va:2,name:'deleting-destructor'}],
 productionWrites:[{va:3,after:4,pointer:'esi',name:'test-cost',fields}]},hooks:[],frozen:false,
 productionCalls:new Map([[1,[call]]]),at:p,currentFrame:()=>20,activeEvent:()=>10,
 Process:{getCurrentThreadId:()=>thread},callerIdentity:p=>({module:'gamemd.exe',rva:p.toString()}),
 productionSnapshot:p=>({pointer:p.toString(),factory_id:p.add(0x10).readU32()}),
 guarded:f=>{try{f();}catch(e){errors.push(e.message);}},append:r=>{r.seq=rows.length+1;rows.push(r);},
 Interceptor:{attach:(address,handler)=>{callbacks.set(address.n,handler);return {};}}};
vm.runInNewContext(source+';installProductionWrites();',sandbox);
const context=()=>({context:{ecx:p(factory),esi:p(factory),eax:p(100),edi:p(17),ebx:p(0xff01)},returnAddress:p(0x4fa000)});
let c=context();allowReads=false;callbacks.get(1).onEnter.call(c);allowReads=true;
memory.set(factory+0x10,42);callbacks.get(1).onLeave.call(c,p(factory));
const firstBirth=rows.at(-1).seq;
memory.set(factory+0x60,100);memory.set(factory+0x71,0);
callbacks.get(3).call(context());const before=rows.at(-1);
assert.equal(before.fields[0].proposed_value,83);assert.equal(before.fields[1].proposed_value,1);
assert.equal(before.call_seq,100);assert.equal(before.lifetime.birth_seq,firstBirth);
memory.set(factory+0x60,83);memory.set(factory+0x71,1);callbacks.get(4).call(context());
assert.equal(rows.at(-1).before_seq,before.seq);assert.equal(rows.at(-1).fields[0].actual_value,83);
c=context();callbacks.get(2).onEnter.call(c);allowReads=false;
callbacks.get(2).onLeave.call(c,p(0));allowReads=true;
c=context();callbacks.get(1).onEnter.call(c);memory.set(factory+0x10,43);callbacks.get(1).onLeave.call(c,p(factory));
assert.equal(rows.at(-1).state.factory_id,43);
callbacks.get(3).call(context());assert.notEqual(rows.at(-1).lifetime.birth_seq,firstBirth);callbacks.get(4).call(context());
assert.deepEqual(errors,[]);
callbacks.get(4).call(context());assert.match(errors.pop(),/without before/);
sandbox.productionCalls.set(1,[{seq:200,p:p(factory+100),name:'wrong'}]);
callbacks.get(3).call(context());assert.match(errors.pop(),/receiver differs/);
sandbox.productionCalls.clear();callbacks.get(3).call(context());assert.equal(rows.at(-1).call_seq,null);callbacks.get(4).call(context());
const count=rows.length;sandbox.frozen=true;callbacks.get(3).call(context());assert.equal(rows.length,count);
console.log('Production writes: operand width/subtraction, before/after links, lifetime address reuse, no post-free reads, errors and frozen guards passed.');
