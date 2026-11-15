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
 {va:2,name:'StartProduction',args:0}],productionPoints:[{va:3,name:'cancel-one-queue',queueCheck:'cancel'},
 {va:4,name:'autoload-enter'},{va:5,name:'autoload-query'},{va:6,name:'autoload-exit'},
 {va:7,name:'cancel-queue-result',queueResult:'cancel'},
 {va:8,name:'produce-buy-queue',queueCheck:'produce'},
 {va:9,name:'produce-queue-result',queueResult:'produce'}]},
 hooks:[],frozen:false,at:p,currentFrame:()=>7,activeEvent:()=>null,
 Process:{getCurrentThreadId:()=>1},callerIdentity:q=>({module:'gamemd.exe',rva:q.toString()}),
 bytes:(q,n)=>'ab'.repeat(n),
 boundedAscii:()=>'',guarded:f=>{try{f();}catch(e){errors.push(e.message);}},
 append:r=>{r.seq=rows.length+1;rows.push(r);},
 Interceptor:{attach(q,callback){callbacks.set(q.n,typeof callback==='function'?{onEnter:callback}:callback);return {detach(){}};}}};
vm.runInNewContext(source+';installProduction();',sandbox);
function context(){return {context:{ecx:p(factory),ebx:p(factory),esi:p(0),esp:p(stack),eax:p(0)},returnAddress:p(0x4fb650)};}
let c=context();callbacks.get(1).onEnter.call(c);callbacks.get(1).onLeave.call(c,p(0xff00));
assert.equal(rows[0].state.object,null);assert.equal(rows[1].return_value,false);
c=context();callbacks.get(2).onEnter.call(c);callbacks.get(2).onLeave.call(c,p(0xdead));
assert.equal('return_value' in rows.at(-1),false,'Void-return EAX must not create false differences');
mem.set(0xa802c8,127);mem.set(0xa802d0,5);
const cancel=context();callbacks.get(3).onEnter.call(cancel);
assert.equal(rows.at(-1).kind,'input-queue-check');
assert.equal(rows.at(-1).accepted_by_capacity,true);
mem.set(0xa802c8,128);mem.set(0xa802d0,6);
assert.equal(callbacks.get(3).onLeave,undefined,'Interior instruction must not use onLeave');
callbacks.get(7).onEnter.call(cancel);
assert.equal(rows.at(-1).kind,'input-queue-result');
assert.equal(rows.at(-1).queue_delta_indicates_enqueue,true);
assert.equal(rows.at(-1).queue_check_seq,rows.at(-2).seq);
assert.equal(rows.at(-1).queued_event_hex,'ab'.repeat(111));
mem.set(0xa802c8,128);mem.set(0xa802d0,6);
const full=context();callbacks.get(3).onEnter.call(full);
assert.equal(rows.at(-1).accepted_by_capacity,false);
callbacks.get(7).onEnter.call(full);
assert.equal(rows.at(-1).queue_delta_indicates_enqueue,false);
assert.equal(rows.at(-1).queued_event_hex,null);
assert.equal(rows.at(-2).attempted_event_hex,'ab'.repeat(111),'Rejected attempts retain the constructed event');
const noPending=rows.length;callbacks.get(7).onEnter.call(context());
assert.equal(rows.length,noPending,'A common join without a cancel check must not fabricate a result');
mem.set(0xa802c8,127);mem.set(0xa802d0,127);
const wrapped=context();callbacks.get(3).onEnter.call(wrapped);
mem.set(0xa802c8,128);mem.set(0xa802d0,0);callbacks.get(7).onEnter.call(wrapped);
assert.equal(rows.at(-1).queue_delta_indicates_enqueue,true,'Ring tail wraps at 128');
mem.set(0xa802c8,10);mem.set(0xa802d0,4);
const wrongStack=context();callbacks.get(3).onEnter.call(wrongStack);
const other=context();other.context.esp=p(stack+4);
const prior=rows.length;callbacks.get(7).onEnter.call(other);assert.equal(rows.length,prior);
callbacks.get(7).onEnter.call(wrongStack);assert.equal(rows.at(-1).queue_delta_indicates_enqueue,false);
mem.set(0xa802c8,10);mem.set(0xa802d0,4);
const buy=context();callbacks.get(8).onEnter.call(buy);
const buyCheck=rows.length;callbacks.get(7).onEnter.call(buy);assert.equal(rows.length,buyCheck);
mem.set(0xa802c8,11);mem.set(0xa802d0,5);callbacks.get(9).onEnter.call(buy);
assert.equal(rows.at(-1).observation_point,'produce-queue-join');
assert.equal(rows.at(-1).name,'produce-buy-queue');
callbacks.get(4).onEnter.call(context());callbacks.get(5).onEnter.call(context());callbacks.get(6).onEnter.call(context());
assert.equal(rows.at(-1).kind,'autoload-exit');assert.equal(rows.at(-2).return_value,0);
mem.set(factory+0x50,513);c=context();callbacks.get(1).onEnter.call(c);
assert.equal(rows.at(-1).state.queue_truncated,true);assert.equal(rows.at(-1).state.queue.length,512);
callbacks.get(1).onLeave.call(c,p(1));
assert.deepEqual(errors,[]);
console.log('Production callback behavior passed: null object, bool/void returns, queue refusal, autoload pairing, bounded queue.');
