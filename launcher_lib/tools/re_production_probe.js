// Read-only observations; no game virtual methods/RNG/CRC are invoked.
const productionCalls = new Map(), autoloadCalls = new Map(), inputQueueCalls = new Map();
function inputQueueResult(thread,group,stackAddress,returnValue) {
  const stack=inputQueueCalls.get(thread)||[],before=stack[stack.length-1];
  if(!before || before.group!==group || before.stack!==stackAddress) return;
  stack.pop();if(!stack.length)inputQueueCalls.delete(thread);
  const count=at(0xa802c8).readS32(),tail=at(0xa802d0).readU32();
  const queued=before.count>=0 && before.count<128 && count===before.count+1 &&
    before.tail<128 && tail===((before.tail+1)&127);
  const row={kind:'input-queue-result',name:before.name,frame:currentFrame(),thread,
    event_seq:before.event_seq,queue_check_seq:before.check_seq,
    queue_count_before:before.count,queue_count_after:count,queue_count_delta:count-before.count,
    queue_tail_before:before.tail,queue_tail_after:tail,queue_delta_indicates_enqueue:queued,
    queued_event_hex:queued?bytes(at(0xa802d4).add(before.tail*111),111):null,
    observation_point:group==='general'?'general-function-return':group+'-queue-join',
    scope:'Audited local queue outcome; not network delivery.'};
  if(returnValue!==undefined)row.return_value=(returnValue.toUInt32()&255)!==0;
  append(row);
}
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
  for(const site of CONFIG.inputQueueTransfers || []) {
    const calls=new Map();
    hooks.push(Interceptor.attach(at(site.va),function(){if(!frozen)guarded(()=>{
      const c=this.context,thread=Process.getCurrentThreadId(),head=at(0xa802cc).readU32();
      if(head>=128)throw new Error('invalid outbound queue head');
      const row={kind:'input-queue-transfer-before',name:site.name,thread,frame:currentFrame(),
        event_seq:activeEvent(),queue_head:head,queue_count:at(0xa802c8).readS32(),
        destination_tail:at(0x8b4200).readU32(),destination_count:at(0x8b41f8).readS32(),
        scheduled_house:at(0xa83d4c).readPointer().add(0x30).readS8(),
        queued_event_hex:bytes(at(0xa802d4).add(head*111),111)};
      if(site.scheduledFrame)row.scheduled_frame=c[site.scheduledFrame].toUInt32();
      else row.scheduled_delay=c.ecx.toUInt32();
      append(row);const stack=calls.get(thread)||[];stack.push({row,stack:c.esp.toString()});calls.set(thread,stack);
    });}));
    for(const end of [site.after,site.bypass]) hooks.push(Interceptor.attach(at(end),function(){if(!frozen)guarded(()=>{
      const thread=Process.getCurrentThreadId(),stack=calls.get(thread)||[],call=stack[stack.length-1];
      if(!call || call.stack!==this.context.esp.toString())return;
      stack.pop();if(!stack.length)calls.delete(thread);
      const before=call.row,validTail=before.destination_tail<16384;
      const count=at(0xa802c8).readS32(),head=at(0xa802cc).readU32();
      const removed=count===before.queue_count-1 && head===((before.queue_head+1)&127);
      append({kind:'input-queue-transfer-after',name:site.name,thread,frame:currentFrame(),
        event_seq:before.event_seq,before_seq:before.seq,observation_point:removed?'dequeue-join':'loop-exit',
        queue_head:head,queue_count:count,destination_tail:at(0x8b4200).readU32(),
        destination_count:at(0x8b41f8).readS32(),
        queued_event_hex:bytes(at(0xa802d4).add(before.queue_head*111),111),
        destination_event_hex:validTail && removed?bytes(at(0x8b4204).add(before.destination_tail*111),111):null,
        scope:'OutList removal and DoList/buffer preparation only; no socket send/receive or remote acknowledgement observed.'});
    });}));
  }
  for(const site of CONFIG.inputQueueFunctions || []) hooks.push(Interceptor.attach(at(site.va),{
    onEnter() {if(!frozen)this.inputQueueCall={thread:Process.getCurrentThreadId(),stack:this.context.esp.toString()};},
    onLeave(value) {if(this.inputQueueCall && !frozen)guarded(()=>{
      inputQueueResult(this.inputQueueCall.thread,site.queueResult,this.inputQueueCall.stack,value);
    });}
  }));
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
  for(const site of CONFIG.productionPoints || []) hooks.push(Interceptor.attach(at(site.va),function() {
      if(frozen)return;guarded(()=>{
        const c=this.context,thread=Process.getCurrentThreadId();
        if(site.queueResult) {
          inputQueueResult(thread,site.queueResult,c.esp.toString());
          return;
        }
        if(site.queueCheck) {
          const count=at(0xa802c8).readS32(),tail=at(0xa802d0).readU32();
          const observation={count,tail,thread,name:site.name,group:site.queueCheck,stack:c.esp.toString(),
            frame:currentFrame(),event_seq:activeEvent()};
          const check={kind:'input-queue-check',name:site.name,frame:observation.frame,thread,
            event_seq:observation.event_seq,queue_count:count,queue_tail:tail,
            attempted_event_hex:bytes(site.eventStackOffset===undefined?c.eax:c.esp.add(site.eventStackOffset),111),
            observation_point:site.queueCheck+'-capacity-check',
            accepted_by_capacity:count<128,
            scope:'Capacity predicate before branch; completion is recorded separately.'};
          append(check);observation.check_seq=check.seq;
          const stack=inputQueueCalls.get(thread)||[];stack.push(observation);inputQueueCalls.set(thread,stack);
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
