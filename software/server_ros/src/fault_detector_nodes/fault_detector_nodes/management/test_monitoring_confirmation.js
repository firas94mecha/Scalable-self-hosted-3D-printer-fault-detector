// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

// Run with Node.js. Uses the real dashboard functions with fake DOM and HTTP.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, 'web_ui/static/js/dashboard.js'), 'utf8');
const code = source.replace(/\binitialize\(\);\s*$/, '');
assert.notEqual(code, source);

function fixture({connected=false, accepted=true, race=false, timeout=false, controller=true, online=true, active=false}={}) {
  const calls = [], prompts = [], elements = new Map();
  const element = {querySelector(selector) {
    if (!elements.has(selector)) elements.set(selector, {dataset:{}, querySelector(){return null;}});
    return elements.get(selector);
  }};
  const state = {id:'monitor01', deviceId:'camera01', printerId:'printer01', hasController:controller,
    element, busy:false, generation:'g1', live:{
      monitoring:{data:{active},error:null},
      device:{data:{known:true,status:online?'polling':'stale'},error:null},
      printer:{data:{known:connected,connection_status:connected?'connected':'disconnected',status:connected?'idle':'unknown'},error:null},
      alarms:{data:null},faults:{data:null}
    }};
  const context = vm.createContext({state, console, confirm: text=>{prompts.push(text);return accepted;}, fetch:async(url, options)=>{
    calls.push({url,options});
    if (timeout) throw new Error('Monitoring service timed out');
    if (race && calls.length===1) return {status:409,ok:false,json:async()=>({message:'Printer control unavailable; confirm monitoring without printer control'})};
    return {status:200,ok:true,json:async()=>({success:true,message:'Monitoring started'})};
  }});
  vm.runInContext(code+'\ncsrfToken="token";runtimeGeneration="g1";',context);
  return {state, calls,prompts,elements,run:expr=>vm.runInContext(expr,context)};
}
(async()=>{
  let f=fixture();
  f.run('renderControls(state)');
  assert.equal(f.elements.get('[data-action="start"]').disabled,false);
  assert.equal(f.elements.get('[data-action="resume"]').disabled,true);
  await f.run('performAction(state,"start")');
  assert.equal(f.prompts.length,1);
  assert.deepEqual(JSON.parse(f.calls[0].options.body),{allow_without_printer_control:true});
  assert.equal(f.calls[0].options.headers['X-ROS-Generation'],'g1');
  console.log('PASS disconnected start explicitly confirmed; resume remains disabled');
  f=fixture({accepted:false}); await f.run('performAction(state,"start")');
  assert.equal(f.calls.length,0); assert.equal(f.prompts.length,1);
  console.log('PASS cancel makes no request');
  f=fixture({connected:true}); await f.run('performAction(state,"start")');
  assert.equal(f.prompts.length,0); assert.equal(f.calls[0].options.body,undefined);
  console.log('PASS connected start unchanged');
  f=fixture({controller:false}); await f.run('performAction(state,"start")');
  assert.equal(f.prompts.length,0); assert.equal(f.calls[0].options.body,undefined);
  console.log('PASS monitor-only unchanged');
  f=fixture({connected:true,race:true}); await f.run('performAction(state,"start")');
  assert.equal(f.prompts.length,1); assert.equal(f.calls.length,2);
  assert.equal(f.calls[0].options.body,undefined); assert.equal(JSON.parse(f.calls[1].options.body).allow_without_printer_control,true);
  console.log('PASS stale connected status prompts on explicit rejection');
  f=fixture({connected:true,timeout:true}); await f.run('performAction(state,"start")');
  assert.equal(f.prompts.length,0); assert.equal(f.calls.length,1);
  console.log('PASS ambiguous timeout not retried');
  f=fixture({online:false}); f.run('renderControls(state)'); await f.run('performAction(state,"start")');
  assert.equal(f.elements.get('[data-action="start"]').disabled,true); assert.equal(f.calls.length,0);
  console.log('PASS offline ESP32 cannot start');
  f=fixture({active:true}); f.run('renderMonitoring(state)');
  assert.match(f.elements.get('[data-role="monitoring-status"]').textContent,/CONTROL UNVERIFIED/);
  assert.equal(f.elements.get('[data-role="monitoring-status"]').dataset.tone,'warn');
  console.log('PASS active degraded monitoring has persistent warning');
})().catch(err=>{console.error(err);process.exitCode=1;});
