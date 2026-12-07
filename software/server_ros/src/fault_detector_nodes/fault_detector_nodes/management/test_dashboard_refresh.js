// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

// Run with Node.js. Uses the real dashboard code and controlled deferred JPEG decoding.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname,'web_ui/static/js/dashboard.js'),'utf8').replace(/\binitialize\(\);\s*$/,'');
const deferred = () => { let resolve,reject; const promise = new Promise((a,b)=>{resolve=a;reject=b;}); return {promise,resolve,reject}; };
function fixture() {
  const nodes=new Map(), revoked=[], timers=new Map(); let now=1000, serial=0, seq=0, responseStatus=200;
  let meta={status:'fresh',frame_id:2,received_at:2,age_seconds:1}, decode=deferred(), started=deferred();
  function get(sel) {if(!nodes.has(sel))nodes.set(sel,{dataset:{},hidden:false,textContent:'',querySelector:()=>null,removeAttribute(name){delete this[name];},replaceWith(other){nodes.set(sel,other);}});return nodes.get(sel);}
  const image=get('.camera-image'); image.src='blob:old'; image.alt='camera'; image.className='camera-image';get('.camera-placeholder').hidden=true;
  const state={id:'monitor01',deviceId:'camera01',printerId:'printer01',backend:'marlin',hasController:true,generation:'g1',element:{querySelector:get,querySelectorAll:()=>[]},imageURL:'blob:old',imageKey:'1:1',displayedCamera:{frame_id:1,age_seconds:1},cameraDeadline:5000,cameraExpiry:null,live:{camera:{data:{status:'fresh',frame_id:1,age_seconds:1}},monitoring:{data:{active:true}},printer:{data:{known:true,connection_status:'connected',status:'printing'}},faults:{data:{faults:{runout:true}}},alarms:{data:null},device:{data:{known:true,status:'polling'}}}};
  class Image { constructor(){this.hidden=false;} removeAttribute(name){delete this[name];} decode(){started.resolve();return decode.promise;} }
  const context=vm.createContext({state,console,Image,performance:{now:()=>now},setTimeout(fn,ms){timers.set(++serial,{fn,ms});return serial;},clearTimeout(id){timers.delete(id);},URL:{createObjectURL:()=>`blob:new${++seq}`,revokeObjectURL:url=>revoked.push(url)},document:{getElementById:get},fetch:async(url)=>url.endsWith('metadata')?{ok:true,status:200,json:async()=>meta}:{ok:responseStatus===200,status:responseStatus,headers:{get:()=> 'image/jpeg'},blob:async()=>({size:10})}});
  vm.runInContext(source+'\n runtimeGeneration="g1"; monitors.set(state.id,state);',context);
  const run=expr=>vm.runInContext(expr,context);
  const role=name=>get(`[data-role="${name}"]`);
  return {state, get,role,run,revoked,timers,started,decode,advance:ms=>{now+=ms;},setMeta:x=>{meta=x;},setResponse:x=>{responseStatus=x;}};
}
(async()=>{
 let f=fixture();f.run('renderCamera(state)'); const original=f.get('.camera-image');const task=f.run('refreshCamera(state)');await f.started.promise;
 assert.equal(f.get('.camera-image'),original);assert.equal(original.hidden,false);assert.equal(f.get('.camera-placeholder').hidden,true);assert.equal(f.role('camera-status').textContent,'Live frame');assert.equal(f.role('frame-id').textContent,'Frame 1');assert.equal(f.state.cameraDeadline,5000);assert.deepEqual(f.revoked,[]);
 f.decode.resolve();await task;assert.notEqual(f.get('.camera-image'),original);assert.equal(f.get('.camera-image').hidden,false);assert.equal(f.role('frame-id').textContent,'Frame 2');assert.equal(f.role('camera-status').textContent,'Live frame');assert.deepEqual(f.revoked,['blob:old']);console.log('PASS old decoded image stays visible until new decoded frame replaces it');
 f=fixture();f.run('renderCamera(state)');const slow=f.run('refreshCamera(state)');await f.started.promise;f.advance(4001);[...f.timers.values()][0].fn();assert.equal(f.get('.camera-image').hidden,true);assert.equal(f.role('camera-status').textContent,'Stale');f.decode.resolve();await slow;assert.equal(f.get('.camera-image').hidden,false);assert.equal(f.role('frame-id').textContent,'Frame 2');console.log('PASS old image expires on its own deadline while replacement loads');
 f=fixture();const bad=f.run('refreshCamera(state)');await f.started.promise;f.decode.reject(new Error('Invalid JPEG'));await bad;assert.equal(f.get('.camera-image').hidden,true);assert.notEqual(f.role('camera-status').textContent,'Live frame');assert.deepEqual(f.revoked.sort(),['blob:new1','blob:old']);console.log('PASS invalid replacement cannot be labeled live; URLs released');
 f=fixture();const expired=f.run('refreshCamera(state)');await f.started.promise;f.advance(15000);f.decode.resolve();await expired;assert.equal(f.get('.camera-image').hidden,true);assert.equal(f.role('camera-status').textContent,'Stale');console.log('PASS late candidate cannot extend freshness');
 f=fixture();const stopped=f.run('refreshCamera(state)');await f.started.promise;f.state.live.monitoring.data.active=false;f.run('renderCamera(state)');f.decode.resolve();await stopped;assert.equal(f.get('.camera-image').hidden,true);assert.equal(f.role('camera-status').textContent,'Monitoring inactive');console.log('PASS session stopped during decode cannot display image');
 f=fixture();const replaced=f.run('refreshCamera(state)');await f.started.promise;f.run('monitors.delete(state.id)');f.decode.resolve();await replaced;assert.equal(f.state.imageURL,'blob:old');assert.deepEqual(f.revoked,['blob:new1']);console.log('PASS obsolete runtime cannot commit candidate');
 f=fixture();f.run('renderPrinter(state)');assert.equal(f.role('printer-badge').textContent,'Control available');f.state.live.printer={data:null,error:'Service request timed out'};f.run('renderPrinter(state); renderMonitoring(state); renderControls(state)');assert.equal(f.role('printer-badge').textContent,'Status not responding');assert.equal(f.role('printer-operation').textContent,'Unknown');assert.match(f.role('printer-message').textContent,/Last reported: Printing/);assert.equal(f.get('[data-action="resume"]').disabled,true);assert.equal(f.run('printerControlVerified(state)'),false);
 f.state.live.printer={data:{known:true,connection_status:'connected',status:'paused',message:'Printer control is not ready'},error:null};f.run('renderPrinter(state); renderMonitoring(state)');assert.equal(f.role('printer-operation').textContent,'Paused');assert.equal(f.role('printer-badge').textContent,'Paused · control restricted');assert.equal(f.role('control-warning').hidden,false);assert.equal(f.run('printerControlVerified(state)'),false);f.state.live.printer={data:{known:true,connection_status:'disconnected',status:'paused'},error:null};f.run('renderPrinter(state)');assert.equal(f.role('printer-operation').textContent,'Unknown');assert.equal(f.role('printer-badge').textContent,'Disconnected');console.log('PASS printer timeout, reported pause and disconnect remain distinct; no false control verification');
})().catch(err=>{console.error(err);process.exitCode=1;});
