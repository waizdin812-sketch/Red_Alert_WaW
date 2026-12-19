'use strict';
// Test intervention only. Appended exclusively for isolated one-client runs.
// This bypasses player event/network dispatch and is NOT multiplayer evidence.
let fixtureAttackAttempted=false;
let fixtureDockFirstFrame=null;
let fixtureDockPosition=null;
let fixtureDockCommanded=false;
function installFixtureAttack() {
  const c=CONFIG.fixtureAttack;
  if(!c) return;
  const setTarget=new NativeFunction(at(c.unit_set_target.va),'void',['pointer','pointer'],
    {abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
  const queueMission=new NativeFunction(at(c.unit_queue_mission.va),'uint8',['pointer','int','uint8'],
    {abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
  const setDestination=new NativeFunction(at(c.aircraft_set_destination.va),'void',['pointer','pointer','uint8'],
    {abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
  const planeMission=new NativeFunction(at(c.aircraft_queue_mission.va),'uint8',['pointer','int','uint8'],
    {abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'});
  hooks.push(Interceptor.attach(at(c.logic_update_candidate.va),{onEnter(){
    if(frozen || fixtureAttackAttempted || currentFrame()<60) return;
    guarded(()=>{
      try {
      const candidates=Array.from(mapObjects.values()).filter(item=>{
        const p=item.pointer;
        return p.add(CONFIG.objectIdOffset).readU32()===item.id && p.readPointer().equals(item.vtable) &&
          p.add(0x81).readU8()===0 && p.add(0x6c).readS32()>0;
      });
      const targets=candidates.filter(item=>item.typeOffset===0x520 &&
        damageSnapshot(item.pointer,{typePointerOffset:0x520}).type_id_candidate==='GAAIRC');
      const units=candidates.filter(item=>item.typeOffset===0x6c4 &&
        damageSnapshot(item.pointer,{typePointerOffset:0x6c4}).type_id_candidate==='HTNK');
      if(targets.length!==1 || units.length!==6) throw new Error('Fixture requires one live GAAIRC and six live HTNK');
      const target=targets[0].pointer;
      const planes=candidates.filter(item=>item.kind==='aircraft');
      if(CONFIG.fixtureRequireAircraft && planes.length!==1) {
        fixtureAttackAttempted=true;throw new Error('Required fixture aircraft is missing; attack suppressed');
      }
      if(planes.length) {
        if(planes.length!==1) throw new Error('Expected one aircraft fixture');
        const plane=planes[0].pointer,coords=[0,4,8].map(o=>plane.add(0x9c+o).readS32());
        if(!fixtureDockCommanded) {
          fixtureDockCommanded=true;
          const table=plane.readPointer();
          if(!table.add(0x480).readPointer().equals(at(c.aircraft_set_destination.va)) ||
             !table.add(0x1e8).readPointer().equals(at(c.aircraft_queue_mission.va)))
            throw new Error('Aircraft fixture command dispatch changed');
          append({kind:'fixture-intervention',phase:'dock-command-begin',frame:currentFrame(),
            plane:plane.toString(),airport:target.toString(),action:'SetDestination(airport,true); QueueMission(Enter,true)'});
          setDestination(plane,target,1);
          const accepted=planeMission(plane,7,1);
          append({kind:'fixture-intervention',phase:'dock-command-return',frame:currentFrame(),
            plane:plane.toString(),airport:target.toString(),queue_return:accepted,
            mission_after:plane.add(0xac).readS32(),radio_plane:radioSnapshot(plane),radio_airport:radioSnapshot(target)});
          return;
        }
        const linked=radioSnapshot(target).links.includes(plane.toString()) &&
          radioSnapshot(plane).links.includes(target.toString());
        const position=JSON.stringify(coords);
        if(!linked || position!==fixtureDockPosition) {
          fixtureDockFirstFrame=linked?currentFrame():null;fixtureDockPosition=position;return;
        }
        if(currentFrame()-fixtureDockFirstFrame<120) return;
        append({kind:'fixture-docking-observation',frame:currentFrame(),plane:plane.toString(),
          airport:target.toString(),coordinates:coords,stationary_since_frame:fixtureDockFirstFrame,
          plane_mission:plane.add(0xac).readS32(),radio_plane:radioSnapshot(plane),radio_airport:radioSnapshot(target),
          scope:'Reciprocal radio links and stationary coordinates; further landing semantics require verification'});
      }
      fixtureAttackAttempted=true;
      for(const unit of units) {
        const p=unit.pointer,table=p.readPointer();
        if(!table.add(0x3c8).readPointer().equals(at(c.unit_set_target.va)) ||
           !table.add(0x1e8).readPointer().equals(at(c.unit_queue_mission.va)))
          throw new Error('Fixture virtual command dispatch changed');
      }
      append({kind:'fixture-intervention',phase:'begin',frame:currentFrame(),thread:Process.getCurrentThreadId(),
        action:'SetTarget(GAAIRC); QueueMission(Attack,true)',target:target.toString(),
        units:units.map(i=>i.pointer.toString()),scope:'Synthetic local command; bypasses player/network event dispatch'});
      for(const unit of units) {
        const p=unit.pointer;
        setTarget(p,target);
        const accepted=queueMission(p,1,1);
        append({kind:'fixture-intervention',phase:'unit-command-return',frame:currentFrame(),
          pointer:p.toString(),target:target.toString(),queue_return:accepted,
          target_after:p.add(0x2b4).readPointer().toString(),
          mission_after:p.add(0xac).readS32(),queued_mission_after:p.add(0xb4).readS32()});
      }
      } catch(error) {
        fixtureAttackAttempted=true;
        throw error;
      }
    });
  }}));
}
