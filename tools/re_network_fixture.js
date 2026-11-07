'use strict';
// Explicit experiment: only sender queues commands; observer never sends.
function installNetworkFixture() {
  const cfg=CONFIG.networkFixture;
  if(!cfg) return;
  const pack=new NativeFunction(at(cfg.targets.pack_target.va),'pointer',['pointer','pointer'],
    {abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
  const enqueue=new NativeFunction(at(cfg.targets.enqueue.va),'uint8',['int','pointer','int','uint8','pointer'],
    {abi:'fastcall',scheduling:'exclusive',exceptions:'propagate'});
  let attempted=false;
  let associationObserved=false;
  hooks.push(Interceptor.attach(at(cfg.targets.logic.va),{onEnter(){
    if(frozen || currentFrame()<60 || attempted) return;
    attempted=true;
    guarded(()=>{
      const live=Array.from(mapObjects.values()).filter(item=>
        item.pointer.add(CONFIG.objectIdOffset).readU32()===item.id &&
        item.pointer.readPointer().equals(item.vtable) && item.pointer.add(0x81).readU8()===0 &&
        item.pointer.add(0x6c).readS32()>0);
      const find=type=>live.filter(item=>damageSnapshot(item.pointer,{typePointerOffset:item.typeOffset}).type_id_candidate===type);
      const units=find('HTNK'),airports=find('GAAIRC'),aircraft=live.filter(item=>item.kind==='aircraft');
      const transport=cfg.scenario==='transport',carriers=transport?find('SAPC'):[];
      if(transport?(units.length!==1 || carriers.length!==1):(units.length!==6 || airports.length!==1))
        throw new Error('Network fixture has unexpected unit/target population');
      if(CONFIG.fixtureRequireAircraft && aircraft.length!==1)
        throw new Error('Network fixture requires exactly one live aircraft at observation frame');
      if(!associationObserved && aircraft.length===1) {
        associationObserved=true;
        append({kind:'fixture-aircraft-observation',phase:'network-runtime',
          frame:currentFrame(),role:cfg.role,aircraft:aircraft[0].pointer.toString(),
          airport:airports[0].pointer.toString(),aircraft_radio:radioSnapshot(aircraft[0].pointer),
          airport_radio:radioSnapshot(airports[0].pointer),
          aircraft_mission:aircraft[0].pointer.add(0xac).readS32(),
          aircraft_coordinates:[0,4,8].map(o=>aircraft[0].pointer.add(0x9c+o).readS32()),
          scope:'Observation only; no direct association or mission-state writes'});
      }
      if(cfg.role!=='sender') return;
      const house=at(0xa83d4c).readPointer(),target=transport?carriers[0].pointer:airports[0].pointer;
      if(house.isNull() || units.some(item=>!item.pointer.add(0x21c).readPointer().equals(house)))
        throw new Error('Network fixture sender does not own all attackers');
      if(transport && !target.add(0x21c).readPointer().equals(house))
        throw new Error('Transport carrier must belong to sender');
      const targetPacked=Memory.alloc(8),none=Memory.alloc(8);
      pack(targetPacked,target);pack(none,ptr(0));
      append({kind:'fixture-intervention',phase:'network-begin',frame:currentFrame(),
        thread:Process.getCurrentThreadId(),role:cfg.role,house:house.add(0x30).readS32(),
        target:target.toString(),target_packed:bytes(targetPacked,5),units:units.map(i=>i.pointer.toString()),
        scenario:transport?'transport':'combat',
        scope:'Synthetic request through native outgoing network queue; no direct target or mission writes'});
      for(const unit of units) {
        const src=Memory.alloc(8);pack(src,unit.pointer);
        const before=at(0xa802c8).readS32(),tail=at(0xa802d0).readS32();
        const accepted=enqueue(transport?7:1,targetPacked,src.readS32(),src.add(4).readU8(),transport?targetPacked:none);
        append({kind:'fixture-intervention',phase:'network-command-return',frame:currentFrame(),
          thread:Process.getCurrentThreadId(),pointer:unit.pointer.toString(),source_packed:bytes(src,5),
          target_packed:bytes(targetPacked,5),accepted,queue_count_before:before,
          queue_count_after:at(0xa802c8).readS32(),queue_tail_before:tail,
          queued_event_hex:accepted?bytes(at(0xa802d4).add(tail*111),111):null});
        if(!accepted) throw new Error('Native outgoing queue rejected fixture mission');
      }
    });
  }}));
}
