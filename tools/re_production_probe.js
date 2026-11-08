// Read-only observations; no game virtual methods/RNG/CRC are invoked.
const productionCalls = new Map(), autoloadCalls = new Map();
function productionIdentity(p, type) {
  if(p.isNull()) return null;
  const value={pointer:p.toString(),candidate_id:p.add(0x10).readU32(),
    vtable:callerIdentity(p.readPointer())};
  if(type) value.type_id=boundedAscii(p.add(0x24),32);
  return value;
}
function productionSnapshot(p) {
  if(p.isNull()) return {null_factory:true};
  const result={pointer:p.toString(),factory_id:p.add(0x10).readU32()};
  try {
    const count=p.add(0x50).readS32(),capacity=p.add(0x48).readS32(),items=p.add(0x44).readPointer();
    result.owner=productionIdentity(p.add(0x6c).readPointer(),false);
    result.object=productionIdentity(p.add(0x58).readPointer(),false);
    result.queue_count=count; result.queue_capacity=capacity;
    result.balance=p.add(0x60).readS32();result.original_balance=p.add(0x64).readS32();
    result.special_item=p.add(0x68).readS32();result.progress=p.add(0x24).readS32();
    result.timer_start=p.add(0x2c).readS32();result.timer_remaining=p.add(0x34).readS32();
    result.timer_duration=p.add(0x38).readS32();result.progress_step=p.add(0x3c).readS32();
    result.suspended=p.add(0x70).readU8();result.manual=p.add(0x71).readU8();
    result.on_hold=p.add(0x5c).readU8();
    if(count<0 || capacity<0 || count>capacity || (count && items.isNull())) {
      result.queue_read_error='invalid queue header'; return result;
    }
    result.queue=[];result.queue_truncated=count>512;
    for(let n=0;n<Math.min(count,512);n++) result.queue.push(productionIdentity(items.add(n*4).readPointer(),true));
  } catch(e) {result.read_error=String(e);}
  return result;
}
function installProduction() {
  for(const site of CONFIG.productionFunctions || []) {
    hooks.push(Interceptor.attach(at(site.va),{
      onEnter() {if(frozen) return;guarded(()=>{
        const thread=Process.getCurrentThreadId(),stack=productionCalls.get(thread)||[];
        const p=this.context.ecx;
        const row={kind:'production-enter',name:site.name,frame:currentFrame(),thread,
          event_seq:activeEvent(),parent_call_seq:stack.length?stack[stack.length-1].seq:null,
          caller:callerIdentity(this.returnAddress),state:productionSnapshot(p),
          args:Array.from({length:site.args},(_,n)=>this.context.esp.add(4+n*4).readU32())};
        if(site.name==='DemandProduction' || site.name==='RemoveOneFromQueue')
          row.type=productionIdentity(this.context.esp.add(4).readPointer(),true);
        append(row);this.productionCall={seq:row.seq,p,thread,event_seq:row.event_seq,name:site.name};
        stack.push(this.productionCall);productionCalls.set(thread,stack);
      });},
      onLeave(value) {if(!this.productionCall) return;guarded(()=>{
        const call=this.productionCall,stack=productionCalls.get(call.thread);
        if(!stack || stack.pop()!==call) throw new Error('production call stack mismatch');
        if(frozen)return;
        const row={kind:'production-leave',name:call.name,frame:currentFrame(),thread:call.thread,
          event_seq:call.event_seq,call_seq:call.seq,state:productionSnapshot(call.p)};
        if(!['SetObject','StartProduction'].includes(call.name)) row.return_value=(value.toUInt32()&255)!==0;
        append(row);
      });}
    }));
  }
  for(const site of CONFIG.productionPoints || []) hooks.push(Interceptor.attach(at(site.va),function(){
    if(frozen)return;guarded(()=>{
      const c=this.context,thread=Process.getCurrentThreadId();
      if(site.name.startsWith('cancel-')) {
        const count=at(0xa802c8).readU32();
        append({kind:'input-queue-check',name:site.name,frame:currentFrame(),thread,
          event_seq:activeEvent(),queue_count:count,accepted_by_capacity:count<128,
          scope:'Capacity predicate before branch; not proof of successful enqueue/delivery'});
        return;
      }
      const stack=autoloadCalls.get(thread)||[];
      if(site.name==='autoload-enter') {
        const row={kind:site.name,frame:currentFrame(),thread,event_seq:activeEvent(),
          state:productionSnapshot(c.ebx),transport:productionIdentity(c.esi,false)};
        append(row);stack.push({seq:row.seq,p:c.ebx});autoloadCalls.set(thread,stack);
      } else if(stack.length) {
        const call=stack[stack.length-1];
        const row={kind:site.name,frame:currentFrame(),thread,event_seq:activeEvent(),call_seq:call.seq};
        if(site.name==='autoload-query') {
          row.return_value=c.eax.toInt32();row.value=boundedAscii(c.esp.add(0x20),32);
        } else {row.state=productionSnapshot(call.p);stack.pop();}
        append(row);
      }
    });
  }));
}
