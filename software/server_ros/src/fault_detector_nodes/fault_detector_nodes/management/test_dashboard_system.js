// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

// Real dashboard lifecycle controller, mocked DOM and HTTP. No hardware or ROS.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const source = fs.readFileSync(path.join(__dirname,'web_ui/static/js/dashboard-system.js'),'utf8');
const running = {state:'running',unit_active:true,ready:true,active_sessions:['monitor01'],message:'Ready',diagnostic_command:'journalctl --user'};
const stopped = {state:'stopped',unit_active:false,ready:false,active_sessions:[],message:'Stopped'};
function fixture(initial, {consent=true, reject=false, timeout=false, failStatus=false}={}) {
  const elements = new Map(), calls=[], prompts=[], events=[];
  let status=initial;
  const $ = id => { if (!elements.has(id)) elements.set(id,{textContent:'',disabled:false,hidden:false,dataset:{},listeners:{},addEventListener(k,f){this.listeners[k]=f;}});return elements.get(id); };
  const context = vm.createContext({document:{getElementById:$,addEventListener(){},hidden:false},window:{dispatchEvent(e){events.push(e.type)},addEventListener(){}},Event:class {constructor(type){this.type=type}},location:{replace(){}},confirm(msg){prompts.push(msg);return consent;},setTimeout(){return 1},clearTimeout(){},fetch:async(url,options)=>{
    calls.push({url,options});
    if (url==='/api/v1/system/status') { if(failStatus) throw new Error('Status unavailable'); return {ok:true,status:200,json:async()=>status}; }
    if (url==='/csrf-token') return {ok:true,status:200,json:async()=>({csrf_token:'a'.repeat(43)})};
    if(timeout) throw new Error('Network timeout');
    if(reject) return {ok:false,status:409,json:async()=>({error:'Confirmation required'})};
    status={state: url.endsWith('/stop')?'stopping':url.endsWith('/start')?'starting':'restarting',ready:false,active_sessions:null};
    return {ok:true,status:202,json:async()=>({status:'accepted'})};
  }});
  vm.runInContext(source,context);
  const settle=()=>new Promise(resolve=>setImmediate(resolve));
  return {$,calls,prompts,events,settle,posts:()=>calls.filter(x=>x.options.method==='POST'),click:async id=>{await $('system-'+id).listeners.click();await settle();}};
}
(async()=>{
  let f=fixture(stopped);await f.settle();assert.equal(f.$('system-start').disabled,false);assert.equal(f.$('system-stop').disabled,true);await f.click('start');assert.equal(f.prompts.length,0);assert.equal(f.posts().length,1);assert.equal(f.posts()[0].url,'/api/v1/system/start');assert.deepEqual(JSON.parse(f.posts()[0].options.body),{confirm_interruption:false});assert.equal(f.posts()[0].options.headers['X-CSRF-Token'],'a'.repeat(43));assert.equal(f.$('system-state').textContent,'Starting');assert.equal(f.$('system-start').disabled,true);console.log('PASS stopped → start, fresh CSRF, accepted != ready');
  f=fixture(running,{consent:false});await f.settle();await f.click('stop');assert.equal(f.prompts.length,1);assert.equal(f.posts().length,0);console.log('PASS cancel interruption makes no POST');
  f=fixture(running);await f.settle();await f.click('stop');assert.equal(f.posts().length,1);assert.equal(JSON.parse(f.posts()[0].options.body).confirm_interruption,true);assert.match(f.prompts[0],/does not pause, cancel or resume/);assert.equal(f.$('system-state').textContent,'Stopping');console.log('PASS stop confirms physical print unaffected');
  f=fixture({...running,active_sessions:null});await f.settle();assert.match(f.$('system-sessions').textContent,/not verified/);await f.click('restart');assert.equal(f.prompts.length,1);assert.equal(f.posts().length,1);assert.equal(JSON.parse(f.posts()[0].options.body).confirm_interruption,true);console.log('PASS unknown sessions require explicit interruption confirmation');
  f=fixture(stopped,{reject:true});await f.settle();await f.click('restart');assert.equal(f.posts().length,1);assert.equal(f.prompts.length,0);assert.match(f.$('system-feedback').textContent,/Confirmation required/);console.log('PASS server rejection is not automatically retried');
  f=fixture(running,{timeout:true});await f.settle();await f.click('restart');assert.equal(f.posts().length,1);assert.match(f.$('system-feedback').textContent,/Network timeout/);console.log('PASS ambiguous timeout is not retried');
  for(const s of ['external','unavailable','starting','stopping','restarting']) { f=fixture({state:s,ready:false,active_sessions:null});await f.settle();for(const op of ['start','stop','restart']){assert.equal(f.$('system-'+op).disabled,true);await f.click(op)}assert.equal(f.posts().length,0); }console.log('PASS unverifiable or transitioning backend disables controls');
  f=fixture(running,{failStatus:true});await f.settle();assert.equal(f.$('system-state').textContent,'Unavailable');assert.equal(f.$('system-stop').disabled,true);assert.match(f.$('system-sessions').textContent,/not verified/);assert.match(f.$('system-details').textContent,/Status unavailable/);console.log('PASS status failure fails closed');
  f=fixture({state:'failed',unit_active:true,ready:false,active_sessions:null,missing_nodes:['/monitor01/fault_manager'],missing_services:['/status'],receiver_ready:false,diagnostic_command:'journalctl --user'});await f.settle();assert.equal(f.$('system-start').disabled,true);assert.equal(f.$('system-stop').disabled,false);assert.match(f.$('system-details').textContent,/Missing node/);assert.match(f.$('system-details').textContent,/HTTP receiver unavailable/);assert.equal(f.$('system-command').hidden,false);console.log('PASS failed managed unit retains stop/restart and diagnostics');
  f=fixture(running);await f.settle();const p=f.click('restart');await f.click('restart');await p;assert.equal(f.posts().length,1);console.log('PASS duplicate click cannot submit two operations');
})().catch(err=>{console.error(err);process.exitCode=1;});
