// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

// Run with Node.js. Presentation tests against the actual dashboard script.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname,'web_ui/static/js/dashboard.js'),'utf8');
const code = source.replace(/\binitialize\(\);\s*$/, '');
assert.notEqual(code, source);
const nodes = new Map(), metrics = new Map(), timers = [];
const flags = {spaghetti:false,runout:true,tangle:false,stuck:false};
function node() {return {dataset:{},hidden:false,textContent:'',querySelector:()=>null,removeAttribute(){}};}
function get(selector) {if(!nodes.has(selector))nodes.set(selector,node());return nodes.get(selector);}
const signals = Object.fromEntries(['faults','alarms'].map(group=>[group,Object.keys(flags).map(key=>{
  const item=node(), value=node();item.dataset.key=key;item.querySelector=selector=>selector==='.signal-value'?value:null;item.value=value;return item;
})]));
const element={querySelector:get,querySelectorAll:selector=>signals[selector.includes('"faults"')?'faults':'alarms']};
const state={id:'monitor01',deviceId:'camera01',printerId:'printer01',backend:'marlin',hasController:true,element,generation:'g1',imageURL:null,imageError:null,cameraDeadline:2000,live:{monitoring:{data:{active:true}},device:{data:{known:true,status:'polling'}},printer:{data:{known:false,status:'idle',connection_status:'disconnected'}},faults:{data:{faults:flags}},alarms:{data:{known:true,alarms:flags,acknowledged:true}},camera:{data:{status:'fresh',frame_id:1,age_seconds:2}}}};
const context=vm.createContext({state,console,performance:{now:()=>1000},setTimeout:(fn,delay)=>{timers.push({fn,delay});return timers.length;},clearTimeout(){},URL:{revokeObjectURL(){}},document:{getElementById(id){if(!metrics.has(id))metrics.set(id,node());return metrics.get(id);}}});
vm.runInContext(code+'\n runtimeGeneration="g1"; monitors.set(state.id,state);',context);
const run=expr=>vm.runInContext(expr,context);
const role=name=>get(`[data-role="${name}"]`);
run('renderDevice(state); renderMonitoring(state); renderPrinter(state); renderFaults(state); renderAlarms(state)');
assert.equal(role('device-status').textContent,'Device connected');assert.match(role('monitoring-status').textContent,/CONTROL UNVERIFIED/);assert.equal(role('control-warning').hidden,false);assert.equal(role('printer-operation').textContent,'Unknown');assert.equal(signals.faults[1].value.textContent,'Active');assert.equal(signals.alarms[1].value.textContent,'Acknowledged');console.log('PASS device, printer, fault and acknowledged alarm are independent');
state.live.alarms.data={known:true,alarms:{runout:false},acknowledged:false};run('renderAlarms(state)');assert.equal(role('alarm-summary').textContent,'Unavailable');assert.equal(signals.alarms[1].value.textContent,'Unknown');console.log('PASS incomplete alarm data does not become a clear state');
state.live.monitoring.data.active=false;run('renderCamera(state)');assert.equal(role('camera-status').textContent,'Monitoring inactive');assert.equal(get('.camera-image').hidden,true);console.log('PASS inactive camera cannot appear live');
state.live.monitoring.data.active=true;state.imageURL='blob:test';state.cameraDeadline=2000;run('renderCamera(state)');assert.equal(role('camera-status').textContent,'Live frame');assert.equal(get('.camera-image').hidden,false);assert.equal(timers.at(-1).delay,1000);timers.at(-1).fn();assert.equal(role('camera-status').textContent,'Stale');assert.equal(get('.camera-image').hidden,true);console.log('PASS frame expires locally before the next refresh');
state.live.camera.data={status:'fresh',age_seconds:null};run('renderCamera(state)');assert.equal(role('camera-status').textContent,'Feed unknown');assert.equal(get('.camera-image').hidden,true);console.log('PASS missing camera age cannot be live');
state.backend='mock';state.live.printer.data={known:true,status:'printing',connection_status:'connected'};run('renderMonitoring(state); renderPrinter(state)');assert.equal(role('printer-badge').textContent,'Simulated');assert.match(role('control-warning').textContent,/No physical printer/);console.log('PASS mock does not imply physical protection');
run('monitors.set("monitor02",{live:{faults:{data:null,error:"unavailable"},alarms:{data:null},monitoring:{data:null},camera:{data:null}}}); updateSummary()');assert.equal(metrics.get('metric-faults').textContent,'≥1');assert.equal(metrics.get('metric-alarms').textContent,'—');console.log('PASS partial totals do not masquerade as complete counts');
