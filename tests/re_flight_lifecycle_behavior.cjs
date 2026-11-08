const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../tools/re_flight_probe.js'), 'utf8');

function failedInstall(retain, badBytes=false) {
  const calls=[];
  const pointer={add(){return this;},readByteArray(){return new Uint8Array([0x90]).buffer;}};
  const sandbox={
    CONFIG:{module:'gamemd.exe',preferredBase:0x400000,retainHooksOnFailure:retain,
      sites:badBytes?[{va:0x400000,bytes:'cc'}]:[],productionFunctions:[{}]},
    Process:{arch:'ia32',getModuleByName:()=>({base:pointer})},
    Interceptor:{flush:()=>calls.push('flush')},rpc:{exports:{}},calls
  };
  vm.runInNewContext(source + String.fromCharCode(10) + 'function installProduction(){' +
    'calls.push("attach");hooks.push({detach(){calls.push("detach");}});' +
    'throw new Error("partial install failure");}',sandbox);
  assert.throws(()=>sandbox.rpc.exports.start(),badBytes?/loaded bytes differ/:/partial install failure/);
  const state=sandbox.rpc.exports.drain();
  if(badBytes) {
    assert.deepEqual(calls,[]);
  } else {
    assert.equal(state.frozen,true);
    assert.equal(state.freeze_reason,'installation-error');
    assert.deepEqual(calls,retain?['attach']:['attach','detach','flush']);
  }
}
failedInstall(true);
failedInstall(false);
failedInstall(true,true);
console.log('Partial installation: retain and freeze on failure; preflight rejects before attach.');
