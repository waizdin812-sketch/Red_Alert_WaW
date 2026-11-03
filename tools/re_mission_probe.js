'use strict';
// Local-validation evidence: call input/return, not exhaustive field writes.
function installMissionTransitions() {
  const pending=new Map();
  const stores=new Map();
  const policies=new Map();
  const invalidationCalls=new Map();
  const associationCalls=new Map();
  const associationAssignments=new Map();
  const associationMethods=new Map();
  const watchedTargets=new Map();
  const targetValue=p=>({pointer:p.toString(),candidate_id:p.isNull()?null:p.add(CONFIG.objectIdOffset).readU32()});
  const snapshot=p=>({pointer:p.toString(),candidate_id:p.add(CONFIG.objectIdOffset).readU32(),
    vtable:callerIdentity(p.readPointer()),mission:p.add(0xac).readS32(),queued_mission:p.add(0xb4).readS32()});
  for(const site of CONFIG.missionSites||[]) {
    hooks.push(Interceptor.attach(at(site.va),function(){if(!frozen) guarded(()=>{
      const thread=Process.getCurrentThreadId(),stack=eventStacks.get(thread),event=stack&&stack[stack.length-1];
      if(!event || event.event_type!==4) return;
      const c=this.context,p=c.edi,object=snapshot(p);
      if(!c.ecx.equals(p)) throw new Error('Mission receiver register mismatch');
      const row={kind:'mission-call-before',name:site.name,frame:currentFrame(),thread,event_seq:event.seq,
        site:callerIdentity(at(site.va)),method:callerIdentity(p.readPointer().add(site.virtualOffset).readPointer()),
        object,argument_raw:c.esp.readU32()};
      if(site.name==='queue') row.argument={mission:c.esp.readS32(),force:c.esp.add(4).readU32()};
      if(site.name==='target'||site.name==='destination') {
        const arg=c.esp.readPointer();
        row.argument={pointer:arg.toString(),candidate_id:arg.isNull()?null:arg.add(CONFIG.objectIdOffset).readU32()};
        if(site.name==='target' && !arg.isNull()) watchedTargets.set(arg.toString(),row.argument.candidate_id);
        if(site.name==='destination') row.argument.force=c.esp.add(4).readU32();
      }
      append(row);
      const key=thread+':'+site.va,items=pending.get(key)||[];
      items.push({row,p});pending.set(key,items);
    });}));
    hooks.push(Interceptor.attach(at(site.after),function(){if(!frozen) guarded(()=>{
      const thread=Process.getCurrentThreadId(),key=thread+':'+site.va,items=pending.get(key);
      if(!items||!items.length) return;
      const input=items.pop();
      if(activeEvent()!==input.row.event_seq) throw new Error('Mission return event context mismatch');
      const row={kind:'mission-call-after',name:site.name,frame:currentFrame(),thread,event_seq:activeEvent(),
        before_seq:input.row.seq,site:callerIdentity(at(site.after))};
      // Convert returns a mission. Other return-register values are not assigned semantics.
      if(site.name==='convert') row.converted_mission=this.context.eax.toInt32();
      try {
        row.object=snapshot(input.p);
        row.identity_unchanged=row.object.candidate_id===input.row.object.candidate_id &&
          JSON.stringify(row.object.vtable)===JSON.stringify(input.row.object.vtable);
        if(site.name==='target' && row.identity_unchanged)
          row.final_target=targetValue(input.p.add(0x2b4).readPointer());
      } catch(error) {row.read_error=String(error);row.identity_unchanged=false;}
      append(row);
    });}));
  }
  const activationSites=CONFIG.missionActivationSites||[];
  const queueStore=activationSites.find(s=>s.name==='queue-store');
  const queueAfter=activationSites.find(s=>s.name==='queue-store-after');
  const activationEnter=activationSites.find(s=>s.name==='activation-enter');
  const activationReturn=activationSites.find(s=>s.name==='activation-return');
  if(queueStore&&queueAfter) {
    const queueWrites=new Map();
    hooks.push(Interceptor.attach(at(queueStore.va),function(){if(!frozen) guarded(()=>{
      const c=this.context,thread=Process.getCurrentThreadId(),p=c.esi;
      if(p.isNull()) throw new Error('Null queued-mission receiver');
      const calls=pending.get(thread+':'+0x4c73b9),call=calls&&calls.length?calls[calls.length-1]:null;
      const row={kind:'mission-queue-write-before',frame:currentFrame(),thread,event_seq:activeEvent(),
        site:callerIdentity(at(queueStore.va)),caller:callerIdentity(this.returnAddress),
        pointer:p.toString(),candidate_id:p.add(CONFIG.objectIdOffset).readU32(),
        vtable:callerIdentity(p.readPointer()),offset:0xb4,old_value:p.add(0xb4).readS32(),
        proposed_value:c.eax.toInt32(),source_call_seq:call&&call.p.equals(p)&&
          call.row.event_seq===activeEvent()?call.row.seq:null};
      append(row);const stack=queueWrites.get(thread)||[];stack.push({row,p});queueWrites.set(thread,stack);
    });}));
    hooks.push(Interceptor.attach(at(queueAfter.va),function(){if(!frozen) guarded(()=>{
      const thread=Process.getCurrentThreadId(),stack=queueWrites.get(thread);
      if(!stack||!stack.length) throw new Error('Missing queued-mission store context');
      const input=stack.pop(),p=input.p,c=this.context;
      if(!c.esi.equals(p)) throw new Error('Queued-mission receiver changed');
      append({kind:'mission-queue-write-after',frame:currentFrame(),thread,event_seq:activeEvent(),
        before_seq:input.row.seq,site:callerIdentity(at(queueAfter.va)),pointer:p.toString(),
        candidate_id:p.add(CONFIG.objectIdOffset).readU32(),vtable:callerIdentity(p.readPointer()),
        offset:0xb4,actual_value:p.add(0xb4).readS32()});
    });}));
  }
  if(activationEnter&&activationReturn) {
    hooks.push(Interceptor.attach(at(activationEnter.va),{onEnter(){
      this.activation=null;if(frozen) return;
      guarded(()=>{const p=this.context.ecx;if(p.isNull()) throw new Error('Null mission activation receiver');
        const before=snapshot(p);if(before.queued_mission===-1) return;
        const row={kind:'mission-activation-before',frame:currentFrame(),thread:Process.getCurrentThreadId(),
          event_seq:activeEvent(),site:callerIdentity(at(activationEnter.va)),caller:callerIdentity(this.returnAddress),object:before};
        append(row);this.activation={row,p};
      });
    },onLeave(){
      if(frozen||!this.activation) return;
      guarded(()=>{const input=this.activation,after=snapshot(input.p);
        append({kind:'mission-activation-after',frame:currentFrame(),thread:Process.getCurrentThreadId(),
          event_seq:activeEvent(),before_seq:input.row.seq,site:callerIdentity(at(activationReturn.va)),
          object:after,identity_unchanged:after.candidate_id===input.row.object.candidate_id&&
            JSON.stringify(after.vtable)===JSON.stringify(input.row.object.vtable)});
      });
    }}));
  }
  for(const site of CONFIG.missionTargetPolicy||[]) {
    if(site.name==='field11c-method') {
      hooks.push(Interceptor.attach(at(site.va),{onEnter(){
        this.associationMethod=null;if(frozen) return;
        guarded(()=>{const thread=Process.getCurrentThreadId(),c=this.context;
          const item={pointer:c.ecx.toString(),candidate_id:c.ecx.add(0x10).readU32(),
            vtable:callerIdentity(c.ecx.readPointer()),caller:callerIdentity(this.returnAddress),
            method:callerIdentity(at(site.va)),argument_raw:c.esp.add(4).readU32(),
            frame:currentFrame(),thread,event_seq:activeEvent()};
          const stack=associationMethods.get(thread)||[];stack.push(item);
          associationMethods.set(thread,stack);this.associationMethod=item;
        });
      },onLeave(){
        if(frozen || !this.associationMethod) return;
        guarded(()=>{const stack=associationMethods.get(Process.getCurrentThreadId())||[];
          if(stack.pop()!==this.associationMethod) throw new Error('Association method context mismatch');
        });
      }}));
      continue;
    }
    if(site.name==='field11c-assign' || site.name==='field11c-assigned') {
      hooks.push(Interceptor.attach(at(site.va),function(){if(frozen) return;guarded(()=>{
        const c=this.context,thread=Process.getCurrentThreadId();
        if(site.name==='field11c-assign') {
          if(associationAssignments.has(thread)) throw new Error('Overlapping field11c assignment');
          const p=c.ebp;
          const stack=associationMethods.get(thread)||[],method=stack.length?stack[stack.length-1]:null;
          const row={kind:'field-write-before',name:'Assignment.Field11C',frame:currentFrame(),thread,
            event_seq:activeEvent(),site:callerIdentity(at(site.va)),pointer:p.toString(),
            candidate_id:p.add(0x10).readU32(),vtable:callerIdentity(p.readPointer()),offset:0x11c,
            old_value:p.add(0x11c).readU32(),proposed_value:c.esi.toUInt32(),
            source:targetValue(c.esi),source_vtable:callerIdentity(c.esi.readPointer()),
            method_context:method,method_context_matches:!!method && method.pointer===p.toString() &&
              method.candidate_id===p.add(0x10).readU32() && method.event_seq===activeEvent() &&
              JSON.stringify(method.vtable)===JSON.stringify(callerIdentity(p.readPointer()))};
          append(row);associationAssignments.set(thread,{row,p});
        } else {
          const input=associationAssignments.get(thread);
          if(!input || !input.p.equals(c.ebp)) throw new Error('Missing field11c assignment input');
          append({kind:'field-write-after',frame:currentFrame(),thread,event_seq:activeEvent(),
            before_seq:input.row.seq,site:callerIdentity(at(site.va)),pointer:input.p.toString(),
            candidate_id:input.p.add(0x10).readU32(),vtable:callerIdentity(input.p.readPointer()),
            offset:0x11c,actual_value:input.p.add(0x11c).readU32()});
          associationAssignments.delete(thread);
        }
      });}));
      continue;
    }
    if(site.name.startsWith('association-')) {
      hooks.push(Interceptor.attach(at(site.va),function(){if(frozen) return;guarded(()=>{
        const c=this.context,thread=Process.getCurrentThreadId();
        if(site.name==='association-check') {
          const watched=watchedTargets.get(c.ebp.toString());
          if(watched===undefined || c.ebp.add(0x10).readU32()!==watched) return;
          if(associationCalls.has(thread)) throw new Error('Overlapping association branch');
          const p=c.esi,old=p.add(0x11c).readPointer(),zero=c.ebx.toUInt32();
          const row={kind:'association-check-before',frame:currentFrame(),thread,event_seq:activeEvent(),
            site:callerIdentity(at(site.va)),pointer:p.toString(),candidate_id:p.add(0x10).readU32(),
            vtable:callerIdentity(p.readPointer()),offset:0x11c,old_value:old.toUInt32(),
            expired_pointer:c.ebp.toUInt32(),zero_register:zero,alive_raw:null,health_raw:null,global_raw:null};
          // Read only operands that this native branch itself will consume.
          if(old.equals(c.ebp) && old.toUInt32()!==zero) {
            row.alive_raw=old.add(0x90).readU8();
            if(row.alive_raw!==(zero&255)) {
              row.health_raw=old.add(0x6c).readU32();
              if(row.health_raw!==zero) row.global_raw=at(0xa8e7ac).readU32();
            }
          }
          append(row);associationCalls.set(thread,{row,p,write:null});
        } else {
          const input=associationCalls.get(thread);
          if(!input) return;
          if(!input.p.equals(c.esi)) throw new Error('Association receiver changed');
          if(site.name==='association-store') {
            if(input.write) throw new Error('Repeated association store');
            const row={kind:'field-write-before',frame:currentFrame(),thread,event_seq:activeEvent(),
              name:'Invalidation.Field11C',site:callerIdentity(at(site.va)),branch_seq:input.row.seq,
              pointer:input.row.pointer,candidate_id:input.row.candidate_id,vtable:input.row.vtable,
              offset:0x11c,old_value:input.p.add(0x11c).readU32(),proposed_value:c.ebx.toUInt32()};
            append(row);input.write=row;
          } else {
            const id=input.p.add(0x10).readU32(),actual=input.p.add(0x11c).readU32();
            if(input.write) append({kind:'field-write-after',frame:currentFrame(),thread,event_seq:activeEvent(),
              before_seq:input.write.seq,pointer:input.p.toString(),candidate_id:id,offset:0x11c,actual_value:actual});
            append({kind:'association-check-after',frame:currentFrame(),thread,event_seq:activeEvent(),
              site:callerIdentity(at(site.va)),before_seq:input.row.seq,pointer:input.p.toString(),candidate_id:id,
              vtable:callerIdentity(input.p.readPointer()),actual_value:actual,write_seq:input.write?input.write.seq:null});
            associationCalls.delete(thread);
          }
        }
      });}));
      continue;
    }
    if(site.name==='invalidation-notify') {
      hooks.push(Interceptor.attach(at(site.va),{onEnter(){
        this.notifyRow=null;if(frozen) return;
        guarded(()=>{
          const c=this.context,p=c.ecx,id=watchedTargets.get(p.toString());
          if(id===undefined || p.add(0x10).readU32()!==id) return;
          const thread=Process.getCurrentThreadId(),stack=invalidationStacks.get(thread)||[];
          const row={kind:'invalidation-notify-before',frame:currentFrame(),thread,event_seq:activeEvent(),
            parent_invalidation_seq:stack.length?stack[stack.length-1]:null,
            site:callerIdentity(at(site.va)),caller:callerIdentity(this.returnAddress),
            expired:targetValue(p),removed_low_byte:c.edx.toUInt32()&255,
            scope:'Previously observed network target pointer and matching candidate ID only'};
          append(row);stack.push(row.seq);invalidationStacks.set(thread,stack);this.notifyRow=row;
        });
      },onLeave(){
        if(frozen || !this.notifyRow) return;
        guarded(()=>{const row=this.notifyRow,thread=Process.getCurrentThreadId();
          const stack=invalidationStacks.get(thread)||[];
          if(stack[stack.length-1]!==row.seq) throw new Error('Invalid notification nesting');
          append({kind:'invalidation-notify-after',frame:currentFrame(),thread,event_seq:activeEvent(),
            before_seq:row.seq,expired:row.expired});stack.pop();
        });
      }}));
      continue;
    }
    if(site.name==='invalidation-clear-call' || site.name==='invalidation-clear-return') {
      hooks.push(Interceptor.attach(at(site.va),function(){if(frozen) return;guarded(()=>{
        const c=this.context,thread=Process.getCurrentThreadId();
        const stack=invalidationCalls.get(thread)||[];
        if(site.name==='invalidation-clear-call') {
          const row={kind:'invalidation-target-before',frame:currentFrame(),thread,event_seq:activeEvent(),
            site:callerIdentity(at(site.va)),object:snapshot(c.esi),
            expired:targetValue(c.ebp),old_target:targetValue(c.esi.add(0x2b4).readPointer()),
            argument:targetValue(c.esp.readPointer()),
            method:callerIdentity(c.esi.readPointer().add(0x3c8).readPointer())};
          append(row);stack.push({row,p:c.esi});invalidationCalls.set(thread,stack);
        } else {
          if(!stack.length) throw new Error('Missing invalidation target call');
          const input=stack.pop();
          if(!c.esi.equals(input.p)) throw new Error('Invalidation receiver changed');
          append({kind:'invalidation-target-after',frame:currentFrame(),thread,event_seq:activeEvent(),
            site:callerIdentity(at(site.va)),before_seq:input.row.seq,object:snapshot(input.p),
            final_target:targetValue(input.p.add(0x2b4).readPointer())});
        }
      });}));
      continue;
    }
    if(site.name==='building-destruction') {
      hooks.push(Interceptor.attach(at(site.va),{onEnter(){
        this.destroyRow=null;if(frozen) return;
        guarded(()=>{const p=this.context.ecx;
          const row={kind:'object-destroy-before',frame:currentFrame(),thread:Process.getCurrentThreadId(),
            event_seq:activeEvent(),site:callerIdentity(at(site.va)),caller:callerIdentity(this.returnAddress),
            pointer:p.toString(),candidate_id:p.add(0x10).readU32(),vtable:callerIdentity(p.readPointer()),
            delete_flags:this.context.esp.add(4).readU32(),scope:'building-deleting-destructor-only'};
          append(row);this.destroyRow=row;
        });
      },onLeave(){
        if(frozen || !this.destroyRow) return;
        guarded(()=>{const row=this.destroyRow;append({kind:'object-destroy-after',
          frame:currentFrame(),thread:Process.getCurrentThreadId(),event_seq:activeEvent(),
          before_seq:row.seq,pointer:row.pointer,candidate_id:row.candidate_id,
          scope:'Destructor wrapper returned; memory not dereferenced or allocator success inferred'});});
      }}));
      continue;
    }
    if(site.name==='id-assignment') {
      hooks.push(Interceptor.attach(at(site.va),{onEnter(){
        this.idAssignment=null;if(frozen) return;
        guarded(()=>{
          // IRTTITypeInfo is the +4 subobject; stdcall this lives on stack.
          const p=this.context.esp.add(4).readPointer().sub(4);
          const row={kind:'object-id-before',frame:currentFrame(),thread:Process.getCurrentThreadId(),
            event_seq:activeEvent(),site:callerIdentity(at(site.va)),caller:callerIdentity(this.returnAddress),
            pointer:p.toString(),old_id:p.add(0x10).readU32()};
          append(row);this.idAssignment={p,row};
        });
      },onLeave(){
        if(frozen || !this.idAssignment) return;
        guarded(()=>{const input=this.idAssignment;append({kind:'object-id-after',
          frame:currentFrame(),thread:Process.getCurrentThreadId(),event_seq:activeEvent(),
          before_seq:input.row.seq,pointer:input.p.toString(),
          assigned_id:input.p.add(0x10).readU32(),vtable:callerIdentity(input.p.readPointer())});});
      }}));
      continue;
    }
    if(site.name==='timer-predicate') {
      hooks.push(Interceptor.attach(at(site.va),{onEnter(){
        this.missionTimer=null;if(frozen) return;
        guarded(()=>{
          const thread=Process.getCurrentThreadId(),calls=pending.get(thread+':'+0x4c7467);
          const call=calls&&calls[calls.length-1];
          if(!call || activeEvent()!==call.row.event_seq || !this.returnAddress.equals(at(0xc2b328))) return;
          const p=this.context.ecx;
          const row={kind:'mission-timer-before',frame:currentFrame(),thread,event_seq:activeEvent(),
            call_seq:call.row.seq,site:callerIdentity(at(site.va)),caller:callerIdentity(this.returnAddress),
            target:targetValue(p),start:p.add(0x18c).readS32(),duration:p.add(0x194).readS32(),
            clock:at(0xa8ed84).readS32()};
          append(row);this.missionTimer=row;
        });
      },onLeave(value){
        if(frozen || !this.missionTimer) return;
        guarded(()=>{const row=this.missionTimer;append({kind:'mission-timer-after',
          frame:currentFrame(),thread:Process.getCurrentThreadId(),event_seq:activeEvent(),
          call_seq:row.call_seq,before_seq:row.seq,predicate_low_byte:value.toUInt32()&255});});
      }}));
      continue;
    }
    hooks.push(Interceptor.attach(at(site.va),function(){if(!frozen) guarded(()=>{
      const thread=Process.getCurrentThreadId(),calls=pending.get(thread+':'+0x4c7467);
      const call=calls&&calls[calls.length-1],c=this.context;
      if(!call || activeEvent()!==call.row.event_seq || !c.esi.equals(call.p)) return;
      const key=thread+':'+call.row.seq;
      const common={frame:currentFrame(),thread,event_seq:activeEvent(),call_seq:call.row.seq,
        site:callerIdentity(at(site.va)),object:snapshot(c.esi)};
      if(site.name==='owner-call') {
        const row={...common,kind:'mission-policy-before',
          method:callerIdentity(at(0x4f9a50)),
          owner_receiver:c.ecx.toString(),owner_argument:c.esp.readPointer().toString(),
          input_target:targetValue(c.edi),current_target:targetValue(c.esi.add(0x2b4).readPointer())};
        append(row);policies.set(key,{row,clear:null});
      } else if(site.name==='clear') {
        const policy=policies.get(key);
        if(!policy) throw new Error('Target clear without owner predicate context');
        const row={...common,kind:'mission-clear-before',policy_seq:policy.row.seq,
          predicate_low_byte:c.eax.toUInt32()&255,offset:0x2b4,
          old_value:targetValue(c.esi.add(0x2b4).readPointer()),
          proposed_value:{pointer:'0x0',candidate_id:null}};
        append(row);policy.clear=row;
      } else {
        const policy=policies.get(key);if(!policy) return;
        const actual=targetValue(c.esi.add(0x2b4).readPointer());
        append({...common,kind:'mission-policy-after',before_seq:policy.row.seq,
          predicate_low_byte:c.eax.toUInt32()&255,
          clear_seq:policy.clear?policy.clear.seq:null,actual_value:actual});
        policies.delete(key);
      }
    });}));
  }
  const write=CONFIG.missionTargetWrite;
  if(write) {
    hooks.push(Interceptor.attach(at(write.va),function(){if(!frozen) guarded(()=>{
      const thread=Process.getCurrentThreadId(),calls=pending.get(thread+':'+0x4c7467);
      const call=calls&&calls[calls.length-1],c=this.context;
      if(!call || activeEvent()!==call.row.event_seq || !c.esi.equals(call.p)) return;
      const row={kind:'mission-target-write-before',frame:currentFrame(),thread,event_seq:activeEvent(),
        call_seq:call.row.seq,site:callerIdentity(at(write.va)),object:snapshot(c.esi),offset:write.offset,
        old_value:targetValue(c.esi.add(write.offset).readPointer()),proposed_value:targetValue(c.edi)};
      append(row);const items=stores.get(thread)||[];items.push({row,p:c.esi});stores.set(thread,items);
    });}));
    hooks.push(Interceptor.attach(at(write.after),function(){if(!frozen) guarded(()=>{
      const thread=Process.getCurrentThreadId(),items=stores.get(thread);
      if(!items||!items.length) return;
      const input=items.pop();
      if(activeEvent()!==input.row.event_seq || !this.context.esi.equals(input.p))
        throw new Error('Target store confirmation context mismatch');
      append({kind:'mission-target-write-after',frame:currentFrame(),thread,event_seq:activeEvent(),
        before_seq:input.row.seq,call_seq:input.row.call_seq,site:callerIdentity(at(write.after)),
        object:snapshot(input.p),offset:write.offset,actual_value:targetValue(input.p.add(write.offset).readPointer())});
    });}));
  }
}
