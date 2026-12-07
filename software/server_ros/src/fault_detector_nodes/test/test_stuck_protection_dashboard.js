// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

// Run with Node.js; exercise the real Dashboard presentation logic and config form mapping.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const base = path.join(__dirname, '../fault_detector_nodes/management/web_ui/static/js');
function load(file) {
  const context = vm.createContext({});
  const source = fs.readFileSync(path.join(base,file),'utf8').replace(/\binitialize\(\);\s*$/,'');
  vm.runInContext(source,context); return context;
}
const d=load('dashboard.js');
const view=(active,p,fault=false,error=null)=>d.stuckProtectionView({error,data:{active,stuck_detection:p}},{stuck:fault});
const valid={state:'WAITING_FOR_EXTRUSION',telemetry_available:true,reason:'available',preparation_timeout_reached:false};
assert.equal(view(false,null).label,'Disabled');
assert.equal(view(true,valid).label,'Waiting for extrusion');
assert.equal(view(true,valid).signal,'unknown');
assert.equal(view(true,{...valid,preparation_timeout_reached:true}).label,'Initial movement not detected');
assert.equal(view(true,{...valid,state:'ARMED'}).signal,'clear');
assert.equal(view(true,{...valid,state:'ARMED',telemetry_available:false,reason:'stale_telemetry'}).signal,'unknown');
assert.match(view(true,{...valid,telemetry_available:false,reason:'pulse_counter_unavailable'}).note,/Update ESP32 firmware/);
assert.equal(view(true,{...valid,telemetry_available:false,preparation_timeout_reached:true}).label,'Initial movement not detected');
assert.equal(view(true,{state:'UNKNOWN'}).signal,'unknown');
assert.equal(view(true,null).signal,'unknown');
assert.equal(view(true,valid,true).signal,'active');
assert.equal(view(true,valid,false,'offline').signal,'unknown');
const c=load('configuration-v6.js');
const monitor={detection:{spaghetti:{critical_spaghetti_confidence:0.8,spaghetti_frame_buffer_size:5,critical_spaghetti_count:3},filament:{filament_motion_timeout_ms:15000}}};
const value=c.snapshot(monitor,'detection');
assert.equal(value.filament.preparation_timeout_ms,600000);
const elements=Object.fromEntries(['confidence','buffer','count','timeout','preparation_timeout'].map(k=>[k,{value:''}]));
const form={elements}; c.writeGroup(form,'detection',value);
assert.equal(elements.timeout.value,15);
assert.equal(elements.preparation_timeout.value,600);
assert.equal(JSON.stringify(c.readGroup(form,'detection')),JSON.stringify(value));
elements.timeout.value='20'; elements.preparation_timeout.value='30';
assert.equal(c.readGroup(form,'detection').filament.filament_motion_timeout_ms,20000);
assert.equal(c.readGroup(form,'detection').filament.preparation_timeout_ms,30000);
// Existing millisecond settings must survive loading and saving without rounding loss.
for (const ms of [1,1001,1005,15001,86400000]) {
  const saved={...value,filament:{filament_motion_timeout_ms:ms,preparation_timeout_ms:ms}};
  c.writeGroup(form,'detection',saved);
  assert.equal(JSON.stringify(c.readGroup(form,'detection')),JSON.stringify(saved));
}
const template=fs.readFileSync(path.join(base,'../../templates/configuration.html'),'utf8');
assert.match(template,/Filament motion timeout \(s\)<input name="timeout" type="number" min="0.001" step="0.001" required>/);
assert.match(template,/Preparation warning timeout \(s\)<input name="preparation_timeout" type="number" min="0.001" max="86400" step="0.001" required>/);
console.log('25 dashboard/configuration assertions passed');
