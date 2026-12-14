// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

"use strict";
// One row per adapter. Detection is a comparison of read-only USB inventories.
// Only the explicitly confirmed, optional verification action opens serial.
(() => {
  const states = new WeakMap();
  const q = (p, name) => p.querySelector(`[data-port-${name}]`);
  const state = p => { if (!states.has(p)) states.set(p, {busy:false, ports:[], baseline:null}); return states.get(p); };
  const fieldset = p => p.closest('fieldset');
  const input = p => fieldset(p).querySelector('[data-printer-port]');
  const baud = p => fieldset(p).querySelector('[name="baud_rate"], #wizard-baud');
  const owner = p => p.closest('form').dataset.printerId || null;
  const signature = p => JSON.stringify([input(p).value.trim(), Number(baud(p).value), owner(p)]);
  const otherOwners = (row, id) => [...new Set([...row.saved_by, ...row.applied_by])].filter(x => x !== id);
  const status = (p, text, kind='info', target='status') => { const el=q(p,target);el.textContent=text;el.dataset.kind=kind; };
  const resetVerification = p => { state(p).verifiedSignature=null;status(p,'Not tested. Optional: stop the backend and make sure the printer is idle before verifying. Opening serial may reset the printer.','info','verification'); };
  const usable = p => p.isConnected && !fieldset(p).hidden && !fieldset(p).disabled && !input(p).disabled;
  const key = row => row.aliases.find(a=>a.includes('/by-path/')) || row.aliases.find(a=>a.includes('/by-id/')) || row.device;
  async function api(url, options={}) {
    const response=await fetch(url,{credentials:'same-origin',cache:'no-store',...options});
    if(response.status===401){window.location.assign('/login');throw new Error('Sign in again');}
    const result=await response.json();if(!response.ok)throw new Error(result.error||result.message||`Request failed (HTTP ${response.status})`);return result;
  }
  async function stopped() {
    const s=await api('/api/v1/system/status');
    if(s.state!=='stopped'||s.unit_active!==false||!Array.isArray(s.active_sessions)||s.active_sessions.length)throw new Error('Stop the backend from Dashboard before disconnecting cables or verifying a printer.');
  }
  function updateDetection(p) {
    const s=state(p);q(p,'detect').textContent=s.baseline?'Find reconnected printer':'Detect printer port';q(p,'cancel').hidden=!s.baseline;
  }
  function aliases(p, preferred) {
    const s=state(p), row=s.ports.find(r=>r.port===q(p,'options').value), select=q(p,'alias');
    select.replaceChildren(new Option(row?'Use preferred path':'Select an adapter first',''));
    if(row){for(const path of row.aliases){select.add(new Option(path===row.port?`${path} (preferred)`:path,path));}select.value=preferred&&row.aliases.includes(preferred)?preferred:row.port;}
  }
  async function inventory(p) {
    const result=await api('/api/v1/printer-ports');
    if(!Array.isArray(result.ports))throw new Error('Invalid port inventory');
    const s=state(p);s.ports=result.ports;s.snapshot=result.applied_snapshot_available===true;
    const select=q(p,'options'), old=select.value;
    select.replaceChildren(new Option('Choose a detected adapter',''));
    for(const row of s.ports){const blocked=otherOwners(row,owner(p));const option=new Option(`${row.description} — ${row.device}${blocked.length?' — reserved by '+blocked.join(', '):''}`,row.port);option.disabled=blocked.length>0;select.add(option);}
    if([...select.options].some(o=>o.value===old&&!o.disabled))select.value=old;
    aliases(p,input(p).value.trim());return s.ports;
  }
  function reportInventory(p){const s=state(p);status(p,s.ports.length?`${s.ports.length} USB adapter(s) detected. Each adapter is listed once.${s.snapshot?'':' Applied configuration not available; reservations may be incomplete.'}`:'No USB serial adapters detected. Connect the printer and refresh, or enter its path manually.');}
  function copyPath(p,row,path){
    if(!usable(p))return false;
    if(otherOwners(row,owner(p)).length){status(p,'This adapter is reserved by another printer.','error');return false;}
    if(!window.confirm(`Use ${row.description} (${row.device}) at ${path}? Confirm this cable belongs to the intended printer, not an ESP32 programming adapter.`))return false;
    input(p).value=path;input(p).dispatchEvent(new Event('input',{bubbles:true}));input(p).dispatchEvent(new Event('change',{bubbles:true}));
    status(p,`Path selected: ${path}. Save the printer definition to keep it.`,'success');return true;
  }
  function candidate(p){const s=state(p);return s.ports.find(r=>r.port===q(p,'options').value);}
  async function detect(p){
    const s=state(p);await stopped();
    if(!s.baseline){
      if(!window.confirm('Make sure the printer is idle and not printing. Disconnect ONLY its USB cable, leaving all other adapters connected. Click OK after disconnecting it to record the baseline.'))return;
      if(!usable(p))return;
      await stopped();const rows=await inventory(p);s.baseline=new Set(rows.map(key));updateDetection(p);
      status(p,'Baseline recorded. Keep the backend stopped. Reconnect ONLY the printer USB cable, then click Find reconnected printer.');return;
    }
    const rows=await inventory(p);const keys=new Set(rows.map(key));const added=rows.filter(r=>!s.baseline.has(key(r)));const removed=[...s.baseline].filter(k=>!keys.has(k));
    if(removed.length||added.length>1){s.baseline=null;updateDetection(p);status(p,'More than the intended connection changed. Start detection again with only the printer cable changed.','error');return;}
    if(!added.length){status(p,'No newly connected adapter found. Check the cable and try Find reconnected printer again.','error');return;}
    s.baseline=null;updateDetection(p);const row=added[0];
    if(otherOwners(row,owner(p)).length){status(p,'New adapter is reserved by another printer. Check the physical connection.','error');return;}
    q(p,'options').value=row.port;aliases(p,row.port);
    if(!copyPath(p,row,row.port))status(p,'New adapter detected. Confirm it belongs to your printer, then use the selected adapter.');
  }
  async function verify(p){
    const s=state(p), path=input(p).value.trim(), rate=Number(baud(p).value), sig=signature(p);
    resetVerification(p);
    if(!Number.isSafeInteger(rate)||rate<1||rate>4000000)throw new Error('Enter a baud rate between 1 and 4000000.');
    await stopped();const rows=await inventory(p);const row=rows.find(r=>r.aliases.includes(path));
    if(!row)throw new Error('Choose a currently detected serial path before verifying.');
    if(otherOwners(row,owner(p)).length)throw new Error('This adapter is reserved by another printer.');
    if(!usable(p)||signature(p)!==sig)throw new Error('Printer settings changed. Verify again.');
    if(!window.confirm(`Verify ${path} at ${rate} baud? Confirm the cable belongs to an idle Marlin printer, no print is running, and other serial applications are closed. Opening serial may reset the printer. Only M115 is sent.`))return;
    status(p,'Testing Marlin firmware response…','info','verification');
    const token=await api('/csrf-token');
    if(!usable(p)||signature(p)!==sig)throw new Error('Printer settings changed. Verify again.');
    const result=await api('/api/v1/printer-ports/verify',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':token.csrf_token},body:JSON.stringify({port:path,device:row.device,printer_id:owner(p),baud_rate:rate,confirm_idle_printer:true})});
    if(!usable(p)||signature(p)!==sig){resetVerification(p);return;}
    if(result.verified!==true||typeof result.firmware!=='string')throw new Error('Marlin firmware was not confirmed.');
    s.verifiedSignature=sig;
    status(p,`Firmware responded at ${rate} baud: ${result.firmware}${result.machine_type?' · '+result.machine_type:''}. Tested path: ${path}. This is a one-time identification, not proof of ongoing printer control.`,'success','verification');
  }
  async function run(p, action){
    const s=state(p);if(s.busy||!usable(p))return;
    s.busy=true;p.dataset.portBusy="true";window.dispatchEvent(new Event("fd-printer-port-busy"));
    try{
      if(action==='refresh'){await inventory(p);reportInventory(p);}
      if(action==='detect')await detect(p);
      if(action==='verify')await verify(p);
    }catch(error){status(p,`${error.message}. ${action==='verify'?'No successful verification recorded.':'Manual entry remains available.'}`,'error',action==='verify'?'verification':'status');if(action==='refresh'){s.ports=[];q(p,'options').replaceChildren(new Option('Discovery unavailable',''));aliases(p);}}
    finally{s.busy=false;delete p.dataset.portBusy;window.dispatchEvent(new Event("fd-printer-port-busy"));}
  }
  // Discovery UI changes must not mark the containing configuration form dirty.
  for(const type of ['input','change'])document.addEventListener(type,event=>{
    const p=event.target.closest?.('[data-port-picker]');
    if(p&&event.target.matches('[data-port-options],[data-port-alias]')){if(type==='change'&&event.target.matches('[data-port-options]'))aliases(p);event.stopPropagation();return;}
    const form=event.target.closest?.('form');if(form&&event.target.matches('[data-printer-port],[name="baud_rate"],#wizard-baud,[name="backend"],#wizard-backend'))for(const picker of form.querySelectorAll('[data-port-picker]'))resetVerification(picker);
  },true);
  window.addEventListener('fd-config-saved',()=>{for(const p of document.querySelectorAll('[data-port-picker]'))if(state(p).verifiedSignature&&state(p).verifiedSignature!==signature(p))resetVerification(p);});
  document.addEventListener('click',event=>{
    const b=event.target.closest?.('[data-port-refresh],[data-port-detect],[data-port-cancel],[data-port-use],[data-port-verify]');if(!b||b.disabled)return;
    const p=b.closest('[data-port-picker]'),s=state(p);if(s.busy||!usable(p))return;
    if(b.hasAttribute('data-port-cancel')){s.baseline=null;updateDetection(p);status(p,'Detection cancelled.');return;}
    if(b.hasAttribute('data-port-use')){const row=candidate(p);if(!row){status(p,'Refresh and select an available adapter first.','error');return;}const path=q(p,'alias').value||row.port;if(row.aliases.includes(path))copyPath(p,row,path);return;}
    void run(p,b.hasAttribute('data-port-refresh')?'refresh':b.hasAttribute('data-port-detect')?'detect':'verify');
  });
})();
