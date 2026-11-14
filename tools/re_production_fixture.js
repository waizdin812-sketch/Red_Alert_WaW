// Test-only requests: constructors plus audited outgoing-queue append semantics.
// Observer never sends. The ordinary dispatcher must execute each request on both peers.
function installProductionFixture() {
  const cfg=CONFIG.productionFixture;
  if(!cfg)return;
  const options={abi:'thiscall',scheduling:'exclusive',exceptions:'propagate'};
  const constructTarget=new NativeFunction(at(cfg.targets.target_constructor.va),'pointer',
    ['pointer','int','int','int','int'],options);
  const constructProduction=new NativeFunction(at(cfg.targets.production_constructor.va),'pointer',
    ['pointer','int','int','int','int','int'],options);
  const constructPlacement=new NativeFunction(at(cfg.targets.placement_constructor.va),'pointer',
    ['pointer','int','int','int','int','int','pointer'],options);
  const pack=new NativeFunction(at(cfg.targets.pack_target.va),'pointer',['pointer','pointer'],options);
  const milliseconds=new NativeFunction(at(0x7e1530).readPointer(),'uint',[],
    {abi:'stdcall',scheduling:'exclusive',exceptions:'propagate'});
  let failed=false,deployed=false,origin=null,step=0,lastFrame=-1,observation=false;
  const unitState=p=>p.isNull()?null:({pointer:p.toString(),id:p.add(0x10).readU32(),
    type:typeName(p,0x6c4),coordinates:[0,4,8].map(o=>p.add(0x9c+o).readS32()),
    mission:p.add(0xac).readS32(),queued:p.add(0xb4).readS32(),alive:p.add(0x90).readU8(),
    limbo:p.add(0x81).readU8(),guard418:p.add(0x418).readU8(),guard504:p.add(0x504).readU32()});
  const schedule=[{delay:0,type:14,label:'produce'},{delay:45,type:15,label:'suspend'},
    {delay:75,type:14,label:'resume'},{delay:110,type:16,label:'abandon'},
    ];
  const cycles=cfg.stressCycles||0;
  if(!Number.isInteger(cycles)||cycles<0||cycles>32)throw new Error('Invalid stress cycles');
  for(let i=0;i<cycles;i++){
    schedule.push({delay:170+i*4,type:14,label:'stress-produce-'+i});
    schedule.push({delay:172+i*4,type:16,label:'stress-abandon-'+i});
  }
  schedule.push({delay:170+cycles*4,type:14,label:'produce-again'});
  function vector(va) {
    const p=at(va),n=p.add(16).readS32(),capacity=p.add(8).readS32(),items=p.add(4).readPointer();
    if(n<0||n>capacity||n>20000||(n&&items.isNull()))throw new Error('Invalid fixture vector '+va);
    return Array.from({length:n},(_,i)=>items.add(i*4).readPointer());
  }
  const typeName=(p,offset)=>{const t=p.add(offset).readPointer();return t.isNull()?null:boundedAscii(t.add(0x24),24);};
  function queueRequest(event,label) {
    const count=at(0xa802c8).readS32(),tail=at(0xa802d0).readS32();
    if(count<0||count>=128||tail<0||tail>=128)throw new Error('Fixture outgoing queue unavailable');
    const destination=at(0xa802d4).add(tail*111);
    destination.writeByteArray(event.readByteArray(111));
    at(0xa83a54).add(tail*4).writeU32(milliseconds());
    at(0xa802d0).writeS32((tail+1)&127);
    at(0xa802c8).writeS32(count+1);
    append({kind:'fixture-intervention',phase:'production-request-queued',frame:currentFrame(),
      role:cfg.role,label,event_type:event.readU8(),house:event.add(2).readU8(),
      event_frame:event.add(3).readU32(),payload_hex:bytes(event.add(7),104),
      queue_count_before:count,queue_count_after:at(0xa802c8).readS32(),queue_tail_before:tail,
      queue_tail_after:at(0xa802d0).readS32(),
      scope:cfg.scope});
  }
  hooks.push(Interceptor.attach(at(cfg.targets.logic.va),{onEnter(){
    if(frozen||failed||currentFrame()<60||currentFrame()===lastFrame)return;
    lastFrame=currentFrame();
    try {
      if(!observation){observation=true;append({kind:'fixture-observation',frame:lastFrame,role:cfg.role,
        name:'production-fixture-start',scope:cfg.scope});}
      if(lastFrame%30===0)append({kind:'fixture-observation',name:'production-factories',
        frame:lastFrame,role:cfg.role,factories:vector(0xa83e30).map(p=>{
          const state=productionSnapshot(p),object=p.add(0x58).readPointer();
          // This fixture produces buildings only; do not reuse this offset for units.
          state.product_type=object.isNull()?null:typeName(object,0x520);return state;
        })});
      if(cfg.role!=='sender')return;
      const house=at(0xa83d4c).readPointer();if(house.isNull())throw new Error('No current house');
      const owned=p=>!p.isNull()&&p.add(0x21c).readPointer().equals(house)&&p.add(0x81).readU8()===0;
      const houseId=house.add(0x30).readS32();
      if(!deployed) {
        const mcvs=vector(0x8b4108).filter(p=>owned(p)&&typeName(p,0x6c4)==='AMCV');
        if(mcvs.length!==1)throw new Error('Expected exactly one sender AMCV, got '+mcvs.length);
        append({kind:'fixture-observation',name:'selected-natural-start-mcv',frame:lastFrame,role:cfg.role,object:unitState(mcvs[0])});
        const target=Memory.alloc(8),event=Memory.alloc(111);
        pack(target,mcvs[0]);constructTarget(event,houseId,9,target.readS32(),target.add(4).readU8());
        queueRequest(event,'deploy-mcv');deployed=true;return;
      }
      const yards=vector(0xa8eb40).filter(p=>owned(p)&&typeName(p,0x520)==='GACNST');
      if(lastFrame%300===0)append({kind:'fixture-observation',name:'production-progress',frame:lastFrame,
        role:cfg.role,step,yards:yards.length,units:vector(0x8b4108).filter(p=>owned(p)&&typeName(p,0x6c4)==='AMCV').map(unitState),
        buildings:vector(0xa8eb40).filter(owned).map(p=>({type:typeName(p,0x520),id:p.add(0x10).readU32()}))});
      if(yards.length!==1)return;
      if(origin===null){origin=lastFrame+120;append({kind:'fixture-observation',name:'yard-observed',
        frame:lastFrame,role:cfg.role,object:productionIdentity(yards[0],false),
        coordinates:[0,4,8].map(o=>yards[0].add(0x9c+o).readS32())});}
      if(step>=schedule.length||lastFrame<origin+schedule[step].delay)return;
      const types=vector(0xa83c68),index=types.findIndex(p=>boundedAscii(p.add(0x24),24)==='GAPOWR');
      if(index<0)throw new Error('GAPOWR type not found');
      const event=Memory.alloc(111),request=schedule[step++];
      constructProduction(event,houseId,request.type,6,index,0);queueRequest(event,request.label);
    } catch(error) {failed=true;append({kind:'fixture-error',frame:lastFrame,role:cfg.role,error:String(error)});}
  }}));
}
