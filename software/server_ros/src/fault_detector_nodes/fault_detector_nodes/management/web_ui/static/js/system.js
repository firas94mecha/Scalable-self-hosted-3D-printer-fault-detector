// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  let state = null, busy = false, polling = false;
  async function json(url, options={}) {
    const r=await fetch(url,{cache:'no-store',credentials:'same-origin',...options});
    if(r.status===401){location.replace('/login');throw new Error('Login required');}
    const d=await r.json(); if(!r.ok){const e=new Error(d.error||'Request failed');e.data=d;throw e;} return d;
  }
  function buttons(){const s=state?.state; for(const op of ['start','stop','restart']) $('system-'+op).disabled=busy||!(op==='start'?['stopped','failed'].includes(s)&&state?.unit_active===false:op==='stop'?state?.unit_active===true:['running','stopped','failed'].includes(s));}
  async function refresh(){if(polling)return;polling=true;try{
    state=await json('/api/v1/system/status');$('system-state').textContent=state.state.toUpperCase();$('system-status').textContent=state.message;
    $('system-sessions').textContent=Array.isArray(state.active_sessions)?`${state.active_sessions.length} active monitoring session(s)`:'Monitoring session state not verified';
    $('system-details').textContent=[...(state.missing_nodes||[]).map(x=>'Missing node: '+x),...(state.unexpected_nodes||[]).map(x=>'Unexpected or duplicate node: '+x),...(state.missing_services||[]).map(x=>'Missing service: '+x),state.receiver_ready===false?'HTTP receiver unavailable':''].filter(Boolean).join('\n');
    $('system-command').textContent=state.diagnostic_command||'';
  }catch(e){state=null;$('system-state').textContent='UNAVAILABLE';$('system-status').textContent=e.message;}finally{polling=false;buttons();}}
  async function operate(op){if(busy)return;let confirmed=false;
    if(op!=='start'&&state?.state!=='stopped'){if(!confirm('Stop or restart monitoring? Fault protection will be interrupted. This does not pause, cancel or resume the physical printer. Ensure it is safe before continuing.'))return;confirmed=true;}
    busy=true;buttons();$('system-feedback').textContent='Submitting…';try{const {csrf_token}=await json('/csrf-token');await json('/api/v1/system/'+op,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf_token},body:JSON.stringify({confirm_interruption:confirmed})});$('system-feedback').textContent='Operation accepted. Watch system status.';}catch(e){$('system-feedback').textContent=e.message;}finally{busy=false;await refresh();buttons();}}
  for(const op of ['start','stop','restart'])$('system-'+op).addEventListener('click',()=>operate(op));$('system-refresh').addEventListener('click',refresh);refresh();setInterval(refresh,2500);
})();
