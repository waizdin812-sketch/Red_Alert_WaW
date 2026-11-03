const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync(require('path').join(__dirname,'../tools/re_mission_probe.js'),'utf8');
function run(orphan=false,changed=false){
 const memory=new Map([[0x1000,0x700000],[0x1010,7],[0x111c,0xdeadbeef],[0x2000,0x710000],[0x2010,8],[0x3004,2]]);
 class P{constructor(n){this.n=n;}add(n){return new P(this.n+n);}toString(){return '0x'+this.n.toString(16);}toUInt32(){return this.n;}isNull(){return this.n===0;}equals(p){return this.n===p.n;}readU32(){assert(memory.has(this.n),'Unexpected dereference '+this.toString());return memory.get(this.n);}readPointer(){return new P(this.readU32());}}
 const callbacks=new Map(),rows=[],errors=[];let thread=1;
 const sandbox={CONFIG:{objectIdOffset:0x10,missionTargetPolicy:[{name:'field11c-method',va:0x739ec0},{name:'field11c-assign',va:0x73a768},{name:'field11c-assigned',va:0x73a76e}]},
   hooks:[],frozen:false,Process:{getCurrentThreadId:()=>thread},at:n=>new P(n),
   Interceptor:{attach(p,f){callbacks.set(p.n,f);return {};}},currentFrame:()=>20,activeEvent:()=>null,
   callerIdentity:p=>({module:'gamemd.exe',rva:'0x'+(p.n-0x400000).toString(16)}),
   guarded:f=>{try{f();}catch(e){errors.push(e.message);}},append:r=>{r.seq=rows.length+1;rows.push(r);}};
 vm.runInNewContext(source+';installMissionTransitions();',sandbox);
 const invocation={context:{ecx:new P(0x1000),esp:new P(0x3000)},returnAddress:new P(0x456789)};
 callbacks.get(0x739ec0).onEnter.call(invocation);
 const call=address=>callbacks.get(address).call({context:{ebp:new P(0x1000),esi:new P(0x2000)}});
 if(!orphan)call(0x73a768);
 memory.set(0x111c,0x2000);if(changed)memory.set(0x1010,99);
 call(0x73a76e);callbacks.get(0x739ec0).onLeave.call(invocation);return {rows,errors};
}
const good=run();assert.equal(good.errors.length,0);assert.equal(good.rows.length,2);
assert.equal(good.rows[0].old_value,0xdeadbeef);assert.equal(good.rows[0].source.candidate_id,8);
assert.equal(good.rows[1].actual_value,0x2000);assert.equal(good.rows[1].before_seq,1);
assert(good.rows[0].method_context_matches);assert.equal(good.rows[0].method_context.argument_raw,2);
assert.equal(good.rows[0].method_context.caller.rva,'0x56789');
assert.equal(run(true).errors.length,1);assert.equal(run(false,true).rows[1].candidate_id,99);
console.log('Assignment callback captures source and actual identity; never dereferences old target.');
