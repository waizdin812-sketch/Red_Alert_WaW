const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../tools/re_flight_probe.js'),'utf8');
const signature='a08048b00084c07439';
function run(flag,mode='valid',equal=false) {
  class P {
    constructor(n){this.n=n;} add(n){return new P(this.n+n);} toUInt32(){return this.n>>>0;}
    readU32(){return this.n===0xa8ed84?900:this.n===0x8b4207?890:0;}
    readU8(){if(this.n===0xb04880){if(mode==='denied')throw Error('denied');return flag;}return 2;}
    readByteArray(){return Uint8Array.from(Buffer.from(mode==='changed'?'90':signature,'hex')).buffer;}
  }
  const sandbox={CONFIG:{module:'gamemd.exe',preferredBase:0x400000,frame:0xa8ed84,
    eventBase:0x8b4204,capacity:10,syncDiagnostics:{selector:0x64cc61,bytes:signature,flag:0xb04880}},
    Process:{getModuleByName:()=>({base:new P(0x400000)})},rpc:{exports:{}}};
  vm.runInNewContext(source,sandbox);
  sandbox.context={edx:new P(123),esi:new P(equal?123:456),eax:new P(0)};
  vm.runInNewContext('guarded(()=>recordMismatch(context));',sandbox);
  const state=sandbox.rpc.exports.drain();
  if(equal){assert.equal(state.rows.length,0);assert.equal(state.frozen,false);return;}
  assert.equal(state.rows.length,1);assert.equal(state.rows[0].kind,'mismatch');
  assert.equal(state.rows[0].local_crc,123);assert.equal(state.rows[0].remote_crc,456);
  assert.equal(state.rows[0].source_frame,888);assert.equal(state.frozen,true);
  assert.equal(state.freeze_reason,'mismatch');assert.equal(state.errors,0);
  const d=state.rows[0].sync_diagnostics;
  if(mode==='valid'){assert.equal(d.raw_enable_mp_sync_debug,flag);
    assert.equal(d.selected_report_if_mismatch,flag?'history-slots':'current-player');}
  else {assert.equal(d.available,false);assert.equal('selected_report_if_mismatch' in d,false);}
  vm.runInNewContext('guarded(()=>recordMismatch(context));',sandbox);
  assert.equal(sandbox.rpc.exports.drain().rows.length,0);
}
for(const flag of [0,1,255])run(flag);
run(0,'denied');run(0,'changed');run(0,'valid',true);
console.log('Mismatch snapshot preserves CRC evidence and freeze on optional diagnostic read failure.');
