'use strict';
// Developer prototype: Frida callbacks are not the final low-overhead recorder.
// CONFIG is prepended by the fingerprinting Python controller.
const queue = [];
const hooks = [];
const crcStacks = new Map();
const crcCounts = new Map();
const rangedStacks = new Map();
const eventStacks = new Map();
const branchStacks = new Map();
const factoryStacks = new Map();
const writeStacks = new Map();
const writerStacks = new Map();
const rngCopyStacks = new Map();
const seedWriteStacks = new Map();
const damageStacks = new Map();
const areaStacks = new Map();
const invalidationStacks = new Map();
const mapObjects = new Map();
let mapSampleFrame = -1;
const captureStartedAt = Date.now();
let seq = 0, dropped = 0, errors = 0, frozen = false, installed = false;
let freezeReason = null;
let rngBaseline = null;
let rngLastFrame = null;
let rngEpoch = 0;
const base = Process.getModuleByName(CONFIG.module).base;
const at = va => base.add(va - CONFIG.preferredBase);
const currentFrame = () => at(CONFIG.frame).readU32();
const scenario = () => at(CONFIG.scenarioGlobal).readPointer();
const state = () => { const p = scenario(); return p.isNull() ? p : p.add(CONFIG.randomOffset); };
const modules = () => Process.enumerateModules().map(m=>({name:m.name,path:m.path,base:m.base.toString(),size:m.size}));
function append(row) {
  if (frozen) return;
  const invalidations=invalidationStacks.size?invalidationStacks.get(Process.getCurrentThreadId()):null;
  if(invalidations && invalidations.length && row.invalidation_seq===undefined)
    row.invalidation_seq=invalidations[invalidations.length-1];
  row.capture_time_ms = Date.now() - captureStartedAt;
  row.seq = ++seq;
  if (queue.length >= CONFIG.capacity) { dropped++; return; }
  queue.push(row);
}
function guarded(f) { try { return f(); } catch (e) { errors++; append({kind:'probe-error', error:String(e)}); } }
function callerIdentity(p) {
  const m = Process.findModuleByAddress(p);
  return m === null ? {module:null, rva:null, unresolved:true} : {module:m.name.toLowerCase(), rva:p.sub(m.base).toString()};
}
function bytes(p, size) {
  return Array.from(new Uint8Array(p.readByteArray(size))).map(x => x.toString(16).padStart(2,'0')).join('');
}
function eventStorage(p) {
  for(const q of [{name:'DoList',base:0x8b4204,capacity:16384,count:0x8b41f8,head:0x8b41fc,tail:0x8b4200},
                  {name:'MegaMissionList',base:0xa83edc,capacity:256,count:0xa83ed0,head:0xa83ed4,tail:0xa83ed8}]) {
    const offset=p.sub(at(q.base)).toInt32();
    if(offset>=0 && offset<q.capacity*111 && offset%111===0) {
      try {return {queue:q.name,slot:offset/111,count:at(q.count).readS32(),
        head:at(q.head).readU32(),tail:at(q.tail).readU32(),scope:'Observed local storage slot; reuse and unobserved writers remain possible.'};}
      catch(e){return {queue:q.name,slot:offset/111,read_error:String(e)};}
    }
  }
  return {queue:'other',scope:'Pointer is outside the two audited dispatch arrays.'};
}
function syncDiagnosticSnapshot() {
  // Optional observation must never suppress the primary mismatch record.
  const site=CONFIG.syncDiagnostics;
  if(!site) return {available:false,reason:'not-configured'};
  try {
    const actual=bytes(at(site.selector),site.bytes.length/2);
    if(actual!==site.bytes) return {available:false,reason:'selector-bytes-mismatch',actual_bytes:actual};
    const flag=at(site.flag).readU8();
    return {available:true,selector_verified:true,raw_enable_mp_sync_debug:flag,
      selected_report_if_mismatch:flag?'history-slots':'current-player',
      scope:'Sampled at CRC comparison; later diagnostic branch execution is not observed'};
  } catch(e) { return {available:false,reason:'read-failed',error:String(e)}; }
}
function recordMismatch(c) {
  if(frozen) return;
  const local=c.edx.toUInt32(),remote=c.esi.toUInt32();
  if(local===remote) return;
  const record=at(CONFIG.eventBase).add(c.eax.toUInt32()*3);
  const eventFrame=record.add(3).readU32(),delay=record.add(13).readU8();
  append({kind:'mismatch',frame:currentFrame(),event_frame:eventFrame,delay,
    source_frame:(eventFrame-delay)>>>0,sender:record.add(2).readU8(),
    event_type:record.readU8(),local_crc:local,remote_crc:remote,
    sync_diagnostics:syncDiagnosticSnapshot()});
  frozen=true;
  freezeReason='mismatch';
}
function boundedAscii(p,limit) {
  const chars=[];
  for(let i=0;i<limit;i++) { const c=p.add(i).readU8(); if(c===0) break; chars.push(c); }
  return String.fromCharCode(...chars);
}
function radioSnapshot(p) {
  const count=p.add(0xe8).readS32(),array=p.add(0xe4).readPointer();
  if(count<0 || count>32) return {capacity:count,read_error:'Unexpected radio capacity'};
  return {capacity:count,links:Array.from({length:count},(_,i)=>array.add(i*4).readPointer().toString())};
}
function randomState(p) {
  const view=new DataView(p.readByteArray(1012));
  return {disabled:view.getUint8(0),i:view.getUint32(4,true),j:view.getUint32(8,true),
    table:Array.from({length:250},(_,n)=>view.getUint32(12+4*n,true))};
}
function randomBaseline(p, mode, caller) {
  const frame=currentFrame();
  if(CONFIG.mapLoadSites && frame>mapSampleFrame+120) {
    mapSampleFrame=frame;
    for(const [key,item] of mapObjects) {
      try {
        const q=item.pointer;
        if(q.add(CONFIG.objectIdOffset).readU32()!==item.id || !q.readPointer().equals(item.vtable)) {
          append({kind:'map-object-state',frame,pointer:key,identity_changed:true});
          mapObjects.delete(key);continue;
        }
        const owner=q.add(0x21c).readPointer();
        append({kind:'map-object-state',frame,object:damageSnapshot(q,{typePointerOffset:item.typeOffset}),
          owner:owner.toString(),owner_name:owner.isNull()?null:boundedAscii(owner.add(0x15ff4),32),
          on_map:q.add(0x74).readU8(),limbo:q.add(0x81).readU8(),alive:q.add(0x90).readU8(),
          current_mission_candidate:q.add(0xac).readS32(),queued_mission_candidate:q.add(0xb4).readS32(),
          radio:radioSnapshot(q),
          coordinates:[0,4,8].map(o=>q.add(0x9c+o).readS32()),
          scope:'Local fixture samples; candidate identity only, not lifecycle proof'});
      } catch(e) {
        append({kind:'map-object-state',frame,pointer:key,read_error:String(e)});mapObjects.delete(key);
      }
    }
  }
  const reason=rngBaseline===null ? 'first-observed-use' :
    (!p.equals(rngBaseline.pointer) ? 'scenario-rng-address-changed' :
      (frame<rngLastFrame ? 'observed-frame-regression' : null));
  if(reason!==null) {
    // Read only in a game callback, immediately before an observed transition.
    // This is NOT the seed/constructor state and is not an atomic multi-thread snapshot.
    const raw=p.readByteArray(1012),view=new DataView(raw);
    const i=view.getUint32(4,true),j=view.getUint32(8,true);
    if(i>=250 || j>=250) throw new Error('invalid RNG baseline indices');
    const row={kind:'rng-state',frame,thread:Process.getCurrentThreadId(),event_seq:activeEvent(),
      epoch:++rngEpoch,reason,mode,caller,pointer:p.toString(),disabled:view.getUint8(0),i,j,
      table:Array.from({length:250},(_,n)=>view.getUint32(12+4*n,true))};
    append(row);
    rngBaseline={pointer:p,seq:row.seq,epoch:row.epoch};
  }
  rngLastFrame=frame;
  return {state_seq:rngBaseline.seq,state_epoch:rngBaseline.epoch};
}
function activeCrc() {
  const stack=crcStacks.get(Process.getCurrentThreadId());
  return stack && stack.length ? stack[stack.length-1] : null;
}
function activeEvent() {
  const stack=eventStacks.get(Process.getCurrentThreadId());
  return stack && stack.length ? stack[stack.length-1].seq : null;
}
function activeDamage() {
  const stack=damageStacks.get(Process.getCurrentThreadId());
  return stack && stack.length ? stack[stack.length-1].seq : null;
}
function activeArea() {
  const stack=areaStacks.get(Process.getCurrentThreadId());
  return stack && stack.length ? stack[stack.length-1].seq : null;
}
function damageSnapshot(p,site) {
  // Snapshot only at entry. Damage can destroy the object before returning.
  const result={pointer:p.toString()};
  if(p.isNull()) return {...result,read_error:'null object'};
  const reads={candidate_id:()=>p.add(CONFIG.objectIdOffset).readU32(),
    vtable:()=>callerIdentity(p.readPointer()),health:()=>p.add(0x6c).readS32()};
  for(const name of Object.keys(reads)) {
    try { result[name]=reads[name](); }
    catch(e) { (result.read_errors||(result.read_errors=[])).push(name); }
  }
  if(site.typePointerOffset!==undefined) {
    try {
      const type=p.add(site.typePointerOffset).readPointer();
      const raw=new Uint8Array(type.add(0x24).readByteArray(24));
      const end=raw.indexOf(0);
      const chars=Array.from(raw.slice(0,end<0?24:end));
      result.type_pointer=type.toString();
      result.type_id_candidate=chars.every(c=>c>=32 && c<127)?String.fromCharCode(...chars):null;
      result.type_id_scope='Local YRpp AbstractTypeClass.ID layout candidate; not cross-client lifetime identity';
    } catch(e) { result.type_id_read_error=true; }
  }
  return result;
}
function operand(context,spec) {
  if (spec.constant!==undefined) return spec.constant;
  if (spec.register) return context[spec.register].toUInt32();
  const p=context[spec.base].add(spec.offset);
  return spec.width===1 ? p.readU8() : p.readU32();
}
function predicate(op,a,b) {
  if(op==='eq') return a===b;
  if(op==='ne') return a!==b;
  if(op==='signed-le') return (a|0)<=(b|0);
  if(op==='and-zero') return (a&b)===0;
  throw new Error('unknown predicate '+op);
}
function install() {
  if (installed) throw new Error('already installed');
  if (Process.arch !== 'ia32') throw new Error('requires x86 target');
  // Preflight EVERY overwrite window before modifying ANY code.
  for (const item of CONFIG.sites) {
    if (bytes(at(item.va), item.bytes.length/2) !== item.bytes)
      throw new Error('loaded bytes differ at '+item.va.toString(16)+'; possible existing hook or different image');
  }
  try {
    if(CONFIG.productionFunctions) installProduction();
    for(const site of CONFIG.damageBranchSites||[]) {
      hooks.push(Interceptor.attach(at(site.va),function(){if(!frozen) guarded(()=>{
        const c=this.context,damage=activeDamage();
        if(damage===null) throw new Error('Damage branch lacks enclosing damage');
        const row={kind:'damage-branch',name:site.name,site:callerIdentity(at(site.va)),
          frame:currentFrame(),thread:Process.getCurrentThreadId(),damage_seq:damage,
          area_seq:activeArea(),event_seq:activeEvent(),object_pointer:c.esi.toString()};
        if(site.name.startsWith('building-')) row.building_pointer=c.esi.toString();
        if(site.name==='building-radio-capacity') {
          row.capacity=c.esi.add(0xe8).readS32();row.array_pointer=c.esi.add(0xe4).readPointer().toString();
        } else if(site.name==='building-radio-candidate') {
          row.index=c.ebx.toUInt32();row.link_pointer=c.eax.toString();
          if(!c.eax.isNull()) row.link=damageSnapshot(c.eax,{});
        } else if(site.name.startsWith('building-linked-')) {
          row.link_pointer=c.edi.toString();
          if(site.name==='building-linked-relationship') {
            row.related_pointer=c.eax.toString();
            row.distance_input=c.esp.readS32();
          } else if(site.name==='building-linked-distance') {
            row.distance_input=c.eax.toInt32();
          } else if(site.name==='building-linked-type-check') {
            const type=c.esi.add(0x520).readPointer();
            row.type_pointer=type.toString();row.type_flag_16cb=type.add(0x16cb).readU8();
          }
          // Iteration-end may follow object destruction: never dereference EDI here.
        } else if(site.name==='aircraft-death-extension-entry') {
          row.aircraft_pointer=c.esi.toString();
        } else {
          row.result=c.eax.toInt32();row.health=c.esi.add(0x6c).readS32();
        }
        append(row);
      });}));
    }
    const mapInputs=new Map();
    for(const site of CONFIG.mapLoadSites||[]) {
      hooks.push(Interceptor.attach(at(site.va),function(){ if(!frozen) guarded(()=>{
        const c=this.context,thread=Process.getCurrentThreadId();
        const row={kind:'map-load',name:site.name,thread,frame:currentFrame(),site:site.va};
        const key=thread+':'+site.name.replace(/-(input|result)$/,'');
        if(site.name.endsWith('-input')) {
          row.input=c.ecx.isNull()?null:boundedAscii(c.ecx,80);
          if(site.name.endsWith('-owner-input')) {
            const count=at(0xA80238).readS32(),list=at(0xA8022C).readPointer();
            row.house_count=count;row.house_names=[];
            if(count>=0 && count<=32) for(let i=0;i<count;i++) {
              const p=list.add(i*4).readPointer();
              row.house_names.push({index:i,pointer:p.toString(),name:boundedAscii(p.add(0x15ff4),32)});
            }
          }
          append(row);mapInputs.set(key,row.seq);return;
        }
        row.input_seq=mapInputs.get(key)||null;mapInputs.delete(key);
        if(site.name==='building-created') {
          row.object=damageSnapshot(c.eax,{typePointerOffset:0x520});
        } else if(site.name==='building-delete') {
          row.object=damageSnapshot(c.ecx,{typePointerOffset:0x520});
          row.caller=callerIdentity(c.esp.readPointer());
          mapObjects.delete(c.ecx.toString());
        } else if(site.name==='unit-placement-result' || site.name==='aircraft-placement-result') {
          row.success=(c.eax.toUInt32()&255)!==0;
          row.object=damageSnapshot(c.esi,{typePointerOffset:0x6c4});
          const offset=site.name.startsWith('aircraft-')?0x28:0x3c;
          row.coordinates=[0,4,8].map(o=>c.esp.add(offset+o).readS32());
        } else if(site.name==='building-placement-result') {
          row.success=(c.eax.toUInt32()&255)!==0;
          row.object=damageSnapshot(c.esi,{typePointerOffset:0x520});
          row.coordinates=[0,4,8].map(o=>c.esp.add(0x50+o).readS32());
        } else row.result=c.eax.toInt32();
        if(site.name.endsWith('-placement-result') && row.success) {
          mapObjects.set(c.esi.toString(),{pointer:c.esi,id:row.object.candidate_id,vtable:c.esi.readPointer(),
            typeOffset:site.name.startsWith('building-')?0x520:0x6c4,kind:site.name.split('-')[0]});
        }
        append(row);
      });}));
    }
    if(CONFIG.areaEntry) hooks.push(Interceptor.attach(at(CONFIG.areaEntry),{
      onEnter() { if(!frozen) guarded(()=>{
        const thread=Process.getCurrentThreadId(),sp=this.context.esp,p=this.context.ecx;
        const inputs={coordinates_pointer:p.toString(),damage:this.context.edx.toInt32(),
          source_pointer:sp.add(4).readPointer().toString(),
          warhead_pointer:sp.add(8).readPointer().toString(),
          affects_tiberium:sp.add(12).readU8()!==0,
          source_house_pointer:sp.add(16).readPointer().toString()};
        try { inputs.coordinates=[p.readS32(),p.add(4).readS32(),p.add(8).readS32()]; }
        catch(e) { inputs.coordinates_read_error=true; }
        const row={kind:'area-enter',frame:currentFrame(),thread,event_seq:activeEvent(),
          parent_area_seq:activeArea(),damage_seq:activeDamage(),
          caller:callerIdentity(this.returnAddress),site:callerIdentity(at(CONFIG.areaEntry)),inputs};
        append(row);
        const stack=areaStacks.get(thread)||[];stack.push(row);areaStacks.set(thread,stack);
        this.areaContext=row;
      }); },
      onLeave(result) { if(this.areaContext) guarded(()=>{
        const row=this.areaContext,stack=areaStacks.get(row.thread);
        if(!stack || stack[stack.length-1]!==row) throw new Error('area context mismatch');
        stack.pop();
        if(!stack.length) areaStacks.delete(row.thread);
        append({kind:'area-leave',frame:currentFrame(),thread:row.thread,event_seq:row.event_seq,
          area_seq:row.seq,damage_seq:row.damage_seq,result:result.toInt32()});
      }); }
    }));
    for(const site of CONFIG.damageFunctions||[]) {
      hooks.push(Interceptor.attach(at(site.va),{
        onEnter() { if(!frozen) guarded(()=>{
          const thread=Process.getCurrentThreadId(),sp=this.context.esp;
          const damage=sp.add(4).readPointer();
          const inputs={damage_pointer:damage.toString(),distance:sp.add(8).readS32(),
            warhead_pointer:sp.add(12).readPointer().toString(),
            attacker_pointer:sp.add(16).readPointer().toString(),
            ignore_defenses:sp.add(20).readU8()!==0,
            prevent_passenger_escape:sp.add(24).readU8()!==0,
            attacking_house_pointer:sp.add(28).readPointer().toString()};
          try { inputs.damage=damage.readS32(); }
          catch(e) { inputs.damage_read_error=true; }
          const row={kind:'damage-enter',frame:currentFrame(),thread,event_seq:activeEvent(),
            parent_damage_seq:activeDamage(),area_seq:activeArea(),name:site.name,site:callerIdentity(at(site.va)),
            caller:callerIdentity(this.returnAddress),object:damageSnapshot(this.context.ecx,site),inputs};
          append(row);
          const stack=damageStacks.get(thread)||[];stack.push(row);damageStacks.set(thread,stack);
          this.damageContext=row;
        }); },
        onLeave(result) { if(this.damageContext) guarded(()=>{
          const row=this.damageContext,stack=damageStacks.get(row.thread);
          if(!stack || stack[stack.length-1]!==row) throw new Error('damage context mismatch');
          stack.pop();
          if(!stack.length) damageStacks.delete(row.thread);
          append({kind:'damage-leave',frame:currentFrame(),thread:row.thread,
            event_seq:row.event_seq,area_seq:row.area_seq,damage_seq:row.seq,result:result.toInt32()});
        }); }
      }));
    }
    if(CONFIG.rngInitializer) hooks.push(Interceptor.attach(at(CONFIG.rngInitializer),{
      onEnter() { if(!frozen) guarded(()=>{
        const p=this.context.ecx;
        const row={kind:'rng-init-before',frame:currentFrame(),thread:Process.getCurrentThreadId(),
          event_seq:activeEvent(),pointer:p.toString(),seed:this.context.esp.add(4).readU32(),
          caller:callerIdentity(this.returnAddress),is_scenario_at_entry:p.equals(state())};
        append(row);this.rngInitialization={p,row};
      }); },
      onLeave() { if(this.rngInitialization && !frozen) guarded(()=>{
        const {p,row}=this.rngInitialization;
        append({kind:'rng-init-after',frame:currentFrame(),thread:row.thread,event_seq:activeEvent(),
          before_seq:row.seq,pointer:p.toString(),is_scenario_at_return:p.equals(state()),...randomState(p)});
      }); }
    }));
    for(const site of CONFIG.rngCopies||[]) {
      hooks.push(Interceptor.attach(at(site.va),function(){ if(!frozen) guarded(()=>{
        const c=this.context,thread=Process.getCurrentThreadId();
        if(!c.edi.equals(state())) throw new Error('unexpected Scenario RNG copy destination');
        const row={kind:'rng-copy-before',frame:currentFrame(),thread,event_seq:activeEvent(),
          site:callerIdentity(at(site.va)),name:site.name,source_pointer:c.esi.toString(),
          pointer:c.edi.toString(),dwords:253,...randomState(c.esi)};
        append(row);
        const key=thread+':'+site.va,stack=rngCopyStacks.get(key)||[];
        stack.push({row,p:c.edi});rngCopyStacks.set(key,stack);
      }); }));
      hooks.push(Interceptor.attach(at(site.after),function(){ if(!frozen) guarded(()=>{
        const thread=Process.getCurrentThreadId(),stack=rngCopyStacks.get(thread+':'+site.va);
        const pending=stack && stack.pop();
        if(!pending) throw new Error('RNG copy confirmation without source');
        if(this.context.ecx.toUInt32()!==0 || !this.context.edi.equals(pending.p.add(1012)))
          throw new Error('unexpected Scenario RNG copy completion registers');
        append({kind:'rng-copy-after',frame:currentFrame(),thread,event_seq:activeEvent(),
          before_seq:pending.row.seq,pointer:pending.p.toString(),...randomState(pending.p)});
      }); }));
    }
    for(const site of CONFIG.writerFunctions||[]) {
      hooks.push(Interceptor.attach(at(site.va),{
        onEnter() { if(!frozen) guarded(() => {
          const p=this.context.ecx,thread=Process.getCurrentThreadId(),fields={};
          for(const field of site.fields) {
            const owner=field.indirect===undefined?p:p.add(field.indirect).readPointer();
            fields[field.name]=field.width===1?owner.add(field.offset).readU8():owner.add(field.offset).readU32();
          }
          const row={kind:'writer-enter',frame:currentFrame(),thread,event_seq:activeEvent(),name:site.name,
            site:callerIdentity(at(site.va)),caller:callerIdentity(this.returnAddress),pointer:p.toString(),
            candidate_id:p.add(CONFIG.objectIdOffset).readU32(),vtable:callerIdentity(p.readPointer()),fields};
          append(row);
          const key=thread+':'+site.va,stack=writerStacks.get(key)||[];
          const entry={row,p,writes:0};stack.push(entry);writerStacks.set(key,stack);this.writerContext=entry;
        }); },
        onLeave() { if(this.writerContext) guarded(() => {
          const entry=this.writerContext,key=entry.row.thread+':'+site.va,stack=writerStacks.get(key);
          if(!stack || stack[stack.length-1]!==entry) throw new Error('writer context mismatch');
          stack.pop();
          append({kind:'writer-leave',frame:currentFrame(),thread:entry.row.thread,event_seq:activeEvent(),
            writer_seq:entry.row.seq,observed_writes:entry.writes,has_power:entry.p.add(0x660).readU8()});
        }); }
      }));
    }
    for(const site of CONFIG.seedWrites||[]) {
      const destination=at(CONFIG.seedGlobal);
      const bypasses=new Map();
      if(site.bypass) hooks.push(Interceptor.attach(at(site.bypass),function(){if(!frozen) guarded(()=>{
        // Audited CMP EAX,5 / JNE shared read; this path does not execute the store.
        if(this.context.eax.toInt32()!==5) {
          const thread=Process.getCurrentThreadId();
          const row={kind:'seed-read-bypass',frame:currentFrame(),thread,
            site:callerIdentity(at(site.bypass)),session_mode:this.context.eax.toInt32(),
            seed_value:destination.readU32(),scope:'Branch bypasses original seed store'};
          append(row);bypasses.set(thread,row);
        }
      });}));
      hooks.push(Interceptor.attach(at(site.va),{
        onEnter() { if(!frozen) guarded(() => {
          const thread=Process.getCurrentThreadId(),key=thread+':'+site.va;
          const row={kind:'seed-write-before',frame:currentFrame(),thread,
            event_seq:activeEvent(),name:site.name,site:callerIdentity(at(site.va)),
            stack_return_candidate:callerIdentity(this.returnAddress),old_value:destination.readU32(),
            proposed_value:this.context[site.source].toUInt32()};
          append(row);
          const stack=seedWriteStacks.get(key)||[];stack.push(row);seedWriteStacks.set(key,stack);
        }); }
      }));
      hooks.push(Interceptor.attach(at(site.after),function(){ if(!frozen) guarded(() => {
        const thread=Process.getCurrentThreadId(),key=thread+':'+site.va;
        const stack=seedWriteStacks.get(key),row=stack && stack.pop();
        if(!row) {
          const bypass=bypasses.get(thread);
          if(!bypass) throw new Error('seed write confirmation without before');
          bypasses.delete(thread);
          append({kind:'seed-read-at-join',frame:currentFrame(),thread,bypass_seq:bypass.seq,
            site:callerIdentity(at(site.after)),seed_value:destination.readU32(),
            scope:'Observed shared read after bypass, not a seed write confirmation'});
          return;
        }
        if(stack.length===0) seedWriteStacks.delete(key);
        append({kind:'seed-write-after',frame:currentFrame(),thread,
          event_seq:activeEvent(),before_seq:row.seq,name:site.name,
          site:callerIdentity(at(site.va)),actual_value:destination.readU32()});
      }); }));
    }
    for(const site of CONFIG.writeSites||[]) {
      hooks.push(Interceptor.attach(at(site.va),function () {
        if(frozen) return;
        guarded(() => {
          const thread=Process.getCurrentThreadId(),p=this.context[site.pointer];
          let writer=null;
          if(site.functionEntry) {
            const stack=writerStacks.get(thread+':'+site.functionEntry);
            writer=stack && stack[stack.length-1];
            if(!writer || !writer.p.equals(p)) throw new Error('write without matching writer entry');
            writer.writes++;
          }
          const row={kind:'field-write-before',frame:currentFrame(),thread,event_seq:activeEvent(),
            writer_seq:writer?writer.row.seq:null,
            caller:writer?writer.row.caller:(site.atFunctionEntry?callerIdentity(this.context.esp.readPointer()):null),
            name:site.name,site:callerIdentity(at(site.va)),pointer:p.toString(),
            candidate_id:p.add(CONFIG.objectIdOffset).readU32(),vtable:callerIdentity(p.readPointer()),
            offset:site.offset,old_value:p.add(site.offset).readU8(),proposed_value:operand(this.context,site.value)&255};
          append(row);
          const key=thread+':'+site.va,stack=writeStacks.get(key)||[];
          stack.push({row,p});writeStacks.set(key,stack);
        });
      }));
      hooks.push(Interceptor.attach(at(site.after),function () {
        if(frozen) return;
        guarded(() => {
          const thread=Process.getCurrentThreadId(),stack=writeStacks.get(thread+':'+site.va);
          const pending=stack && stack.pop();
          if(!pending) throw new Error('field write confirmation lacks input');
          const row=pending.row;
          append({kind:'field-write-after',frame:currentFrame(),thread,event_seq:activeEvent(),
            before_seq:row.seq,pointer:row.pointer,candidate_id:row.candidate_id,offset:site.offset,
            actual_value:pending.p.add(site.offset).readU8()});
        });
      }));
    }
    if (CONFIG.eventEntry) hooks.push(Interceptor.attach(at(CONFIG.eventEntry), {
      onEnter() { if (!frozen) guarded(() => {
        const p=this.context.ecx, thread=Process.getCurrentThreadId();
        const row={kind:'event-enter',frame:currentFrame(),thread,parent_event_seq:activeEvent(),
          caller:callerIdentity(this.returnAddress),event_type:p.readU8(),executed:p.add(1).readU8(),
          house:p.add(2).readS8(),event_frame:p.add(3).readU32(),payload_hex:bytes(p.add(7),104),
          event_storage:eventStorage(p)};
        append(row);
        const stack=eventStacks.get(thread)||[];
        stack.push(row); eventStacks.set(thread,stack); this.eventContext=row;
      }); },
      onLeave() { if (this.eventContext) guarded(() => {
        const row=this.eventContext, stack=eventStacks.get(row.thread);
        if (!stack || stack[stack.length-1]!==row) throw new Error('event context stack mismatch');
        stack.pop();
        append({kind:'event-leave',frame:currentFrame(),thread:row.thread,event_seq:row.seq});
      }); }
    }));
    for (const site of CONFIG.branchSites || []) {
      hooks.push(Interceptor.attach(at(site.inputVa), function () {
        if (frozen) return;
        guarded(() => {
          const event=activeEvent();
          if (event===null) return;
          const thread=Process.getCurrentThreadId(), key=thread+':'+site.va;
          const object=this.context[site.virtualObjectRegister];
          const row={kind:'event-call-input',frame:currentFrame(),thread,event_seq:event,
            site:callerIdentity(at(site.inputVa)),name:site.name,
            virtual_method:callerIdentity(object.readPointer().add(site.virtualOffset).readPointer())};
          append(row);
          const stack=branchStacks.get(key)||[];
          stack.push(row); branchStacks.set(key,stack);
        });
      }));
      hooks.push(Interceptor.attach(at(site.va), function () {
        if (frozen) return;
        guarded(() => {
          const event=activeEvent();
          if (event===null) return;
          const thread=Process.getCurrentThreadId(), key=thread+':'+site.va;
          const stack=branchStacks.get(key), input=stack && stack.pop();
          if (!input || input.event_seq!==event) throw new Error('branch return lacks matching call input');
          const value=this.context[site.register].toUInt32();
          append({kind:'event-branch',frame:currentFrame(),thread:Process.getCurrentThreadId(),
            event_seq:event,site:callerIdentity(at(site.va)),name:site.name,value,
            virtual_method:input.virtual_method,input_seq:input.seq,
            predicate_nonzero:value!==0,
            next_path:callerIdentity(at(value!==0 ? site.nonzeroTarget : site.zeroTarget))});
        });
      }));
    }
    if (CONFIG.factoryEntry) {
      hooks.push(Interceptor.attach(at(CONFIG.factoryEntry), {
        onEnter() { if (!frozen) guarded(() => {
          const event=activeEvent(), thread=Process.getCurrentThreadId();
          const stack=factoryStacks.get(thread)||[];
          // Every invocation gets a marker; an untracked recursive lookup must
          // never inherit an outer production call's candidate observations.
          const marker={thread,tracked:false};
          stack.push(marker); factoryStacks.set(thread,stack); this.factoryContext=marker;
          if (event===null || !this.returnAddress.equals(at(CONFIG.factoryCallerReturn || CONFIG.factoryReturn))) return;
          const pending=branchStacks.get(thread+':'+CONFIG.factoryReturn);
          if (!pending || !pending.length) throw new Error('factory lookup without production call input');
          const input=pending[pending.length-1];
          const row={kind:'factory-enter',frame:currentFrame(),thread,event_seq:event,input_seq:input.seq};
          append(row);
          Object.assign(marker,row,{tracked:true});
        }); },
        onLeave(result) { if(this.factoryContext) guarded(() => {
          const row=this.factoryContext,stack=factoryStacks.get(row.thread);
          if(!stack || stack[stack.length-1]!==row) throw new Error('factory context mismatch');
          stack.pop();
          if(!row.tracked) return;
          append({kind:'factory-leave',frame:currentFrame(),thread:row.thread,event_seq:row.event_seq,
                  factory_seq:row.seq,found:!result.isNull(),
                  candidate_id:result.isNull()?null:result.add(CONFIG.objectIdOffset).readU32()});
        }); }
      }));
      for(const site of CONFIG.factorySites||[]) {
        hooks.push(Interceptor.attach(at(site.va), function () {
          if(frozen) return;
          guarded(() => {
            const thread=Process.getCurrentThreadId(), stack=factoryStacks.get(thread);
            if(!stack || !stack.length) return;
            const call=stack[stack.length-1],c=this.context,p=c[CONFIG.factoryCandidateRegister];
            if(!call.tracked) return;
            const left=operand(c,site.left),right=operand(c,site.right);
            append({kind:'factory-check',frame:currentFrame(),thread,event_seq:call.event_seq,
              factory_seq:call.seq,input_seq:call.input_seq,index:c[CONFIG.factoryIndexRegister].toUInt32(),
              candidate_id:p.add(CONFIG.objectIdOffset).readU32(),vtable:callerIdentity(p.readPointer()),
              pointer:p.toString(),
              site:callerIdentity(at(site.va)),name:site.name,left,right,op:site.op,
              rejects_candidate:predicate(site.op,left,right)});
          });
        }));
      }
    }
    if (CONFIG.rangedEntry) {
      hooks.push(Interceptor.attach(at(CONFIG.rangedEntry), {
        onEnter() {
          if (frozen) return;
          guarded(() => {
            if (!this.context.ecx.equals(state())) return;
            const thread=Process.getCurrentThreadId(), stack=rangedStacks.get(thread)||[];
            this.range={thread,event_seq:activeEvent(),damage_seq:activeDamage(),area_seq:activeArea(),caller:callerIdentity(this.returnAddress),
              low:this.context.esp.add(4).readS32(),high:this.context.esp.add(8).readS32()};
            stack.push(this.range); rangedStacks.set(thread,stack);
          });
        },
        onLeave(result) { if (this.range) guarded(() => {
          append({kind:'rng-range-result',frame:currentFrame(),thread:this.range.thread,event_seq:this.range.event_seq,caller:this.range.caller,
                  damage_seq:this.range.damage_seq,
                  area_seq:this.range.area_seq,
                  low:this.range.low,high:this.range.high,result:result.toInt32()});
          rangedStacks.get(this.range.thread).pop();
        }); }
      }));
      hooks.push(Interceptor.attach(at(CONFIG.rangedStore), function () {
        if (frozen) return;
        guarded(() => {
          const p=this.context.edx;
          if (!p.equals(state())) return;
          const thread=Process.getCurrentThreadId(), stack=rangedStacks.get(thread);
          if (!stack || !stack.length) throw new Error('ranged store without range entry');
          const range=stack[stack.length-1], i=p.add(4).readU32(), j=p.add(8).readU32();
          if(i>=250 || j>=250) throw new Error('invalid ranged RNG index');
          const baseline=randomBaseline(p,'ranged-step',range.caller);
          append({kind:'rng',mode:'ranged-step',frame:currentFrame(),thread,event_seq:range.event_seq,caller:range.caller,
            damage_seq:activeDamage(),
            area_seq:activeArea(),
            ...baseline,
            low:range.low,high:range.high,disabled:p.readU8(),i,j,
            a:p.add(12+4*i).readU32(),b:p.add(12+4*j).readU32(),result:this.context.esi.toUInt32()});
        });
      }));
    }
    hooks.push(Interceptor.attach(at(CONFIG.rngEntry), {
      onEnter() {
        if (frozen) return;
        guarded(() => {
          const p = this.context.ecx;
          if (!p.equals(state())) return;
          const disabled = p.readU8(), i = p.add(4).readU32(), j = p.add(8).readU32();
          if (i >= 250 || j >= 250) throw new Error('invalid random-state index');
          const caller=callerIdentity(this.returnAddress);
          const baseline=randomBaseline(p,'direct',caller);
          this.rng = {kind:'rng', mode:'direct', frame:currentFrame(), thread:Process.getCurrentThreadId(),
            ...baseline,
            event_seq:activeEvent(),damage_seq:activeDamage(),area_seq:activeArea(),
            caller, disabled, i, j,
            a:p.add(12+4*i).readU32(), b:p.add(12+4*j).readU32()};
        });
      },
      onLeave(result) {
        if (this.rng !== undefined) guarded(() => {
          this.rng.result = result.toUInt32(); append(this.rng);
        });
      }
    }));
    hooks.push(Interceptor.attach(at(CONFIG.crcEntry), {
      onEnter() { if (!frozen) guarded(() => {
        const thread=Process.getCurrentThreadId(), frame=currentFrame();
        let counter=crcCounts.get(thread);
        if (!counter || counter.frame!==frame) counter={frame,count:0};
        this.crcContext={frame,call:counter.count++,pending:{},thread,event_seq:activeEvent()};
        crcCounts.set(thread,counter);
        const stack=crcStacks.get(thread)||[];
        stack.push(this.crcContext); crcStacks.set(thread,stack);
      }); },
      onLeave() { if (this.crcContext !== undefined) guarded(() => {
        const context=this.crcContext;
        append({kind:'crc', frame:context.frame, call:context.call, thread:context.thread,
                event_seq:context.event_seq,
                crc:at(CONFIG.accumulator).readU32()});
        crcStacks.get(context.thread).pop();
      }); }
    }));
    for (const site of CONFIG.objectSites || []) {
      hooks.push(Interceptor.attach(at(site.va), function () {
        if (frozen) return;
        guarded(() => {
          const crc=activeCrc();
          if (!crc) throw new Error('object site without active CRC invocation');
          const c=this.context;
          if (site.phase==='input') {
            const p=c[site.pointer], coord=p.add(CONFIG.coordinateOffset);
            const row={kind:'object-input',frame:crc.frame,call:crc.call,collection:site.collection,
              event_seq:activeEvent(),thread:crc.thread,
              index:c[site.index].toUInt32(),object_id:p.add(CONFIG.objectIdOffset).readU32(),
              pointer:p.toString(),vtable:callerIdentity(p.readPointer()),
              coordinates:[coord.readS32(),coord.add(4).readS32(),coord.add(8).readS32()]};
            crc.pending[site.collection]=row;
            append(row);
          } else {
            const input=crc.pending[site.collection];
            if (!input) throw new Error('CRC store lacks matching object input');
            const old=at(CONFIG.accumulator).readU32(), next=c[site.value].toUInt32();
            const rotated=((old<<1)|(old>>>31))>>>0;
            append({kind:'object-contribution',frame:crc.frame,call:crc.call,collection:site.collection,
              index:input.index,object_id:input.object_id,input_seq:input.seq,
              old_crc:old,new_crc:next,contribution:(next-rotated)>>>0});
            delete crc.pending[site.collection];
          }
        });
      }));
    }
    // Arbitrary-instruction callback, BEFORE CMP EDX,ESI.
    hooks.push(Interceptor.attach(at(CONFIG.compare), function () {
      guarded(() => recordMismatch(this.context));
    }));
    if(CONFIG.fixtureAttack) installFixtureAttack();
    if(CONFIG.networkFixture) installNetworkFixture();
    if(CONFIG.productionWrites) installProductionWrites();
    if(CONFIG.productionFixture) installProductionFixture();
    if(CONFIG.missionSites) installMissionTransitions();
    Interceptor.flush();
    installed = true;
    return {frame:currentFrame(), modules:modules(), installed_hook_count:hooks.length};
  } catch (e) {
    frozen=true;
    if(freezeReason===null) freezeReason='installation-error';
    if(!CONFIG.retainHooksOnFailure) {
      for (const h of hooks) h.detach();
      Interceptor.flush();
    }
    throw e;
  }
}
rpc.exports = {
  verify() { return CONFIG.sites.map(s=>({va:s.va,expected:s.bytes,
      actual:bytes(at(s.va),s.bytes.length/2)})); },
  inspect() { return {modules:modules()}; },
  start: install,
  freeze() { frozen=true; if(freezeReason===null) freezeReason='manual';
    return {rows:queue.splice(0),seq,dropped,errors,frozen,freeze_reason:freezeReason}; },
  drain() { return {rows:queue.splice(0), seq, dropped, errors, frozen, freeze_reason:freezeReason}; },
  stop() { frozen=true; if (freezeReason===null) freezeReason='manual';
    for(const h of hooks) h.detach(); Interceptor.flush();
    const restoration=CONFIG.sites.map(s=>({va:s.va,expected:s.bytes,
      actual:bytes(at(s.va),s.bytes.length/2)})).filter(s=>s.expected!==s.actual);
    const active_contexts={};
    for(const [name,stacks] of Object.entries({crc:crcStacks,ranged:rangedStacks,event:eventStacks,
      damage:damageStacks,area:areaStacks,writer:writerStacks,seed:seedWriteStacks}))
      active_contexts[name]=Array.from(stacks.values()).reduce((n,s)=>n+s.length,0);
    return {rows:queue.splice(0),seq,dropped,errors,frozen,freeze_reason:freezeReason,
      restoration_mismatches:restoration,active_contexts}; }
};
