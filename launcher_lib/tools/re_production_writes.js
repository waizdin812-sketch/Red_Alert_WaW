// Read-only observations: selected straight-line stores and factory lifetimes.
const factoryLives=new Map(),productionWritePending=new Map();
function factoryLife(p){const life=factoryLives.get(p.toString());return life?{birth_seq:life.birth_seq,
  candidate_id:life.candidate_id,status:life.status}:null;}
function installProductionWrites(){
  for(const site of CONFIG.productionLifetimes||[]){
    hooks.push(Interceptor.attach(at(site.va),{
      onEnter(){if(frozen)return;guarded(()=>{
        const p=this.context.ecx,thread=Process.getCurrentThreadId(),key=p.toString(),previous=factoryLives.get(key);
        if(site.name==='constructor'){
          const row={kind:'factory-lifetime',phase:'construct-enter',frame:currentFrame(),thread,
            pointer:key,event_seq:activeEvent(),caller:callerIdentity(this.returnAddress),site:callerIdentity(at(site.va)),
            prior_unclosed_birth:previous?previous.birth_seq:null};
          append(row);this.lifeCall={p,row,construct:true};
        }else{
          const row={kind:'factory-lifetime',phase:'destroy-enter',frame:currentFrame(),thread,
            pointer:key,event_seq:activeEvent(),caller:callerIdentity(this.returnAddress),site:callerIdentity(at(site.va)),
            lifetime:factoryLife(p),state:productionSnapshot(p)};
          append(row);this.lifeCall={p,row,construct:false,previous};if(previous)previous.status='destroying';
        }
      });},
      onLeave(value){if(!this.lifeCall||frozen)return;guarded(()=>{
        const c=this.lifeCall,key=c.p.toString();
        if(c.construct){
          const state=productionSnapshot(c.p),row={kind:'factory-lifetime',phase:'construct-leave',
            frame:currentFrame(),thread:c.row.thread,event_seq:c.row.event_seq,pointer:key,
            enter_seq:c.row.seq,state,returned_pointer:value.toString()};
          append(row);factoryLives.set(key,{birth_seq:row.seq,candidate_id:state.factory_id,status:'live'});
        }else{
          append({kind:'factory-lifetime',phase:'destroy-leave',frame:currentFrame(),thread:c.row.thread,
            event_seq:c.row.event_seq,pointer:key,enter_seq:c.row.seq,lifetime:c.row.lifetime});
          // Never dereference released object memory after a deleting destructor.
          if(factoryLives.get(key)===c.previous)factoryLives.delete(key);
        }
      });}
    }));
  }
  for(const site of CONFIG.productionWrites||[]){
    hooks.push(Interceptor.attach(at(site.va),function(){if(frozen)return;guarded(()=>{
      const thread=Process.getCurrentThreadId(),p=this.context[site.pointer],key=thread+':'+site.va;
      const stack=productionCalls.get(thread)||[],call=stack.length?stack[stack.length-1]:null;
      if(call&&!call.p.equals(p))throw new Error('Production store receiver differs from active call');
      const fields=site.fields.map(f=>{
        const old=f.width===1?p.add(f.offset).readU8():p.add(f.offset).readU32();
        const input=f.source?this.context[f.source].toUInt32():f.value;
        const subtract=f.subtract?this.context[f.subtract].toUInt32():null;
        let proposed=input;
        if(f.subtract)proposed=(proposed-subtract)>>>0;
        if(f.width===1)proposed&=255;
        return {name:f.name,offset:f.offset,width:f.width,old_value:old,proposed_value:proposed,
          instruction: f.instruction_va?callerIdentity(at(f.instruction_va)):null,
          operand:{source:f.source||'immediate',value:input,subtract_register:f.subtract||null,subtract_value:subtract}};
      });
      const row={kind:'production-write-before',frame:currentFrame(),thread,event_seq:activeEvent(),
        name:site.name,site:callerIdentity(at(site.va)),confirm_site:callerIdentity(at(site.after)),
        pointer:p.toString(),factory_id:p.add(0x10).readU32(),lifetime:factoryLife(p),
        call_seq:call?call.seq:null,call_name:call?call.name:null,fields};
      append(row);const pending=productionWritePending.get(key)||[];pending.push({row,p});productionWritePending.set(key,pending);
    });}));
    hooks.push(Interceptor.attach(at(site.after),function(){if(frozen)return;guarded(()=>{
      const thread=Process.getCurrentThreadId(),key=thread+':'+site.va,pending=productionWritePending.get(key);
      const entry=pending&&pending.pop();if(!entry)throw new Error('Production store confirmation without before');
      if(!pending.length)productionWritePending.delete(key);
      const row=entry.row,p=entry.p;
      append({kind:'production-write-after',frame:currentFrame(),thread,event_seq:activeEvent(),name:site.name,
        before_seq:row.seq,pointer:p.toString(),factory_id:p.add(0x10).readU32(),lifetime:factoryLife(p),
        call_seq:row.call_seq,fields:row.fields.map(f=>({name:f.name,offset:f.offset,width:f.width,
          actual_value:f.width===1?p.add(f.offset).readU8():p.add(f.offset).readU32()}))});
    });}));
  }
}
