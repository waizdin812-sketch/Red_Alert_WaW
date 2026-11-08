const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../tools/re_production_probe.js'),'utf8');
const mem=new Map(),callbacks=new Map(),rows=[],errors=[];
class P {
 constructor(n){this.n=n;}add(n){return new P(this.n+n);}isNull(){return this.n===0;}
 readU32(){return (mem.get(this.n)||0)>>>0;}readS32(){return this.readU32()|0;}
 readU8(){return this.readU32()&255;}readPointer(){return new P(this.readU32());}
 toString(){return '0x'+this.n.toString(16);}toUInt32(){return this.n>>>0;}toInt32(){return this.n|0;}
}
const p=n=>new P(n),factory=0x10000,stack=0x20000;
mem.set(factory,0x7e0000);mem.set(factory+0x10,42);
mem.set(factory+0x48,600);mem.set(factory+0x44,0x30000);
mem.set(stack,0x4fb650);mem.set(stack+4,0x40000);mem.set(0x40000,0x7e1000);
const sandbox={CONFIG:{productionFunctions:[{va:1,name:'CompletedProduction',args:0},
 {va:2,name:'StartProduction',args:0}],productionPoints:[{va:3,name:'cancel-one-queue'},
 {va:4,name:'autoload-enter'},{va:5,name:'autoload-query'},{va:6,name:'autoload-exit'}]},
 hooks:[],frozen:false,at:p,currentFrame:()=>7,activeEvent:()=>null,
 Process:{getCurrentThreadId:()=>1},callerIdentity:q=>({module:'gamemd.exe',rva:q.toString()}),
 boundedAscii:()=>'',guarded:f=>{try{f();}catch(e){errors.push(e.message);}},
 append:r=>{r.seq=rows.length+1;rows.push(r);},
 Interceptor:{attach(q,callback){callbacks.set(q.n,callback);return {detach(){}};}}};
vm.runInNewContext(source+';installProduction();',sandbox);
function context(){return {context:{ecx:p(factory),ebx:p(factory),esi:p(0),esp:p(stack),eax:p(0)},returnAddress:p(0x4fb650)};}
let c=context();callbacks.get(1).onEnter.call(c);callbacks.get(1).onLeave.call(c,p(0xff00));
assert.equal(rows[0].state.object,null);assert.equal(rows[1].return_value,false);
c=context();callbacks.get(2).onEnter.call(c);callbacks.get(2).onLeave.call(c,p(0xdead));
assert.equal('return_value' in rows.at(-1),false,'Void-return EAX must not create false differences');
mem.set(0xa802c8,128);callbacks.get(3).call(context());
assert.equal(rows.at(-1).accepted_by_capacity,false);
callbacks.get(4).call(context());callbacks.get(5).call(context());callbacks.get(6).call(context());
assert.equal(rows.at(-1).kind,'autoload-exit');assert.equal(rows.at(-2).return_value,0);
mem.set(factory+0x50,513);c=context();callbacks.get(1).onEnter.call(c);
assert.equal(rows.at(-1).state.queue_truncated,true);assert.equal(rows.at(-1).state.queue.length,512);
callbacks.get(1).onLeave.call(c,p(1));
assert.deepEqual(errors,[]);
console.log('Production callback behavior passed: null object, bool/void returns, queue refusal, autoload pairing, bounded queue.');
