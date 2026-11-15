const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../tools/re_flight_probe.js'),'utf8');
let denied=false;
class P {
 constructor(n){this.n=n;}add(n){return new P(this.n+n);}sub(p){return new P(this.n-p.n);}
 toInt32(){return this.n|0;}readS32(){if(denied)throw Error('denied');return 1;}
 readU32(){return 0;}
}
const sandbox={CONFIG:{module:'gamemd.exe',preferredBase:0x400000},
 Process:{getModuleByName:()=>({base:new P(0x400000)})},rpc:{exports:{}}};
vm.runInNewContext(source+';globalThis.storage=eventStorage;',sandbox);
assert.equal(sandbox.storage(new P(0x8b4204)).slot,0);
assert.equal(sandbox.storage(new P(0x8b4204+16383*111)).slot,16383);
assert.equal(sandbox.storage(new P(0x8b4204+16384*111)).queue,'other');
assert.equal(sandbox.storage(new P(0x8b4205)).queue,'other');
assert.equal(sandbox.storage(new P(0xa83edc+255*111)).slot,255);
assert.equal(sandbox.storage(new P(0xa83edc+256*111)).queue,'other');
denied=true;assert.match(sandbox.storage(new P(0x8b4204)).read_error,/denied/);
console.log('Dispatch storage bounds, packed alignment and read failures verified.');
