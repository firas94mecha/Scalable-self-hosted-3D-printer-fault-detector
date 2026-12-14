// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

// Exercises the real shared navigation script with an isolated fake DOM and API.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, 'web_ui/static/js/unified-v2-admin_navigation.js'), 'utf8');
const settle = () => new Promise(resolve => setImmediate(resolve));
function fixture(state, logoutStatus=200) {
  const calls=[], redirects=[], alerts=[], events={};
  const logout={hidden:true,dataset:{},addEventListener:(name,fn)=>events[name]=fn};
  const response=(status,data)=>({status,ok:status>=200&&status<300,json:async()=>data});
  const document={hidden:false,querySelector:s=>s==='.fd-nav'?{}:null,getElementById:id=>id==='fd-logout'?logout:null,addEventListener:()=>{}};
  const context={document,location:{replace:p=>redirects.push(p)},window:{addEventListener:()=>{},alert:m=>alerts.push(m)},setInterval:()=>{},
    fetch:async (url,options)=>{calls.push({url,options});if(url==='/session')return response(200,state);if(url==='/csrf-token')return response(200,{csrf_token:'a'.repeat(43)});if(url==='/logout')return response(logoutStatus,{});throw Error('Unexpected request');}};
  vm.runInNewContext(source,context);
  return {calls,redirects,alerts,logout,click:()=>events.click({preventDefault(){}})};
}
(async()=>{
 let f=fixture({authenticated:true,password_enabled:true,setup_required:false});await settle();assert.equal(f.logout.hidden,false);await f.click();assert.deepEqual(f.calls.map(x=>x.url),['/session','/csrf-token','/logout']);assert.equal(f.calls[2].options.method,'POST');assert.equal(f.calls[2].options.headers['X-CSRF-Token'],'a'.repeat(43));assert.deepEqual(f.redirects,['/login']);console.log('PASS protected logout uses fresh CSRF and POST');
 f=fixture({authenticated:true,password_enabled:false,setup_required:false});await settle();assert.equal(f.logout.hidden,true);assert.equal(f.calls.length,1);console.log('PASS passwordless mode hides logout');
 f=fixture({authenticated:false,setup_required:false});await settle();assert.deepEqual(f.redirects,['/login']);console.log('PASS unauthenticated session redirects');
 f=fixture({authenticated:false,setup_required:true});await settle();assert.deepEqual(f.redirects,['/setup']);console.log('PASS first-run setup redirects');
 f=fixture({authenticated:true,password_enabled:true},503);await settle();await f.click();assert.equal(f.alerts.length,1);assert.deepEqual(f.redirects,[]);assert.equal(f.logout.dataset.busy,undefined);console.log('PASS failed logout reports error without false success');
})().catch(err=>{console.error(err);process.exitCode=1;});
