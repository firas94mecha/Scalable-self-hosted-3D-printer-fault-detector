(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const titles = ['Register device','Provision ESP32-CAM','Verify connectivity','Associate printer','Configure notifications','Review and finish'];
  let step = 1, device = '', config = null, busy = false, credential = null;
  let verification = null, telegram = false, runtime = null, lifecycle = null, system = null;
  const provision = window.FDESP32Provisioning;
  const message = (text, kind='info') => { $('wizard-feedback').textContent = text; $('wizard-feedback').dataset.kind = kind; };
  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
  async function api(path, method='GET', body) {
    const options = {method, credentials:'same-origin', cache:'no-store'};
    if(method !== 'GET') {
      const token = await api('/csrf-token');
      options.headers = {'Content-Type':'application/json','X-CSRF-Token':token.csrf_token};
      options.body = JSON.stringify(body || {});
    }
    const response = await fetch(path, options);
    if(response.status === 401) { location.replace('/login'); throw new Error('Sign in again'); }
    const data = await response.json().catch(() => ({}));
    if(!response.ok) throw new Error(data.error || data.message || `Request failed (${response.status})`);
    return data;
  }
  const devicePath = () => `/api/v1/devices/${encodeURIComponent(device)}`;
  const monitorId = () => config?.devices?.[device]?.monitor_id;
  const monitorPath = suffix => `/api/v1/monitors/${encodeURIComponent(monitorId())}/${suffix}`;
  const accessoryBusy = () => provision.isBusy() || Boolean(document.querySelector('[data-port-busy="true"]'));
  function controls() {
    const blocked = busy || accessoryBusy();
    // Do not change the disabled state owned by the shared provisioning or port picker.
    for (const section of document.querySelectorAll('[data-step]')) section.inert = busy;
    $('wizard-previous').disabled = blocked || step <= 2;
    $('wizard-provision-next').disabled = blocked;
    $('wizard-test-telegram').disabled = blocked || !telegram;
    for (const button of document.querySelectorAll('[data-step] button:not(#esp32-provisioning button):not([data-port-picker] button)')) {
      if (button.id === 'wizard-test-telegram' || button.id === 'wizard-provision-next') continue;
      button.disabled = blocked;
    }
    $('wizard-register').querySelector('button').disabled = blocked || Boolean(device);
  }
  window.addEventListener('fd-provisioning-busy',controls);
  window.addEventListener('fd-printer-port-busy',controls);
  async function loadConfig() {
    config = (await api('/api/v1/config')).config;
    if (device && (!Object.hasOwn(config.devices, device) || !config.monitors[monitorId()])) throw new Error('This device is no longer registered. Exit to Configuration.');
  }
  async function getCredential() { credential = device ? await api(devicePath()+'/credentials') : null; return credential; }
  const hasCredential = () => credential?.configured === true && credential.revoked !== true;
  async function getTelegram() {
    try {
      telegram = (await api('/api/v1/telegram/credentials')).configured === true;
      $('wizard-telegram-status').textContent = telegram ? 'Credentials configured (not displayed).' : 'Credentials not configured.';
    } catch (e) { telegram=false; $('wizard-telegram-status').textContent=e.message; }
    controls();
  }
  async function runtimeStatus() {
    [runtime, lifecycle, system] = await Promise.all([api('/api/v1/runtime/config'), api('/api/v1/config/status'), api('/api/v1/system/status')]);
  }
  const ready = s => s.state === 'running' && s.ready === true && s.unit_active === true;
  const stopped = s => s.state === 'stopped' && s.unit_active === false && Array.isArray(s.active_sessions) && s.active_sessions.length === 0;
  const applied = () => ready(system) && lifecycle.state === 'applied' && runtime.config && Object.hasOwn(runtime.config.devices,device) && Boolean(runtime.generation) && runtime.generation === system.generation;
  const checked = () => applied() && verification?.ok && verification.device === device && verification.generation === runtime.generation;
  function renderVerification() {
    $('wizard-connect-status').textContent = (applied() ? 'Device is loaded in the ready backend.' : 'Device is not yet applied to a ready backend.') + ' ' + (checked() ? 'Fresh authenticated heartbeat verified.' : 'Fresh authenticated heartbeat not verified for the current backend.');
  }
  function renderSummary() {
    const m=config.monitors[monitorId()], values=[['Device',device],['Credential',hasCredential()?'Active server credential':'Missing or revoked — provision device'],['Printer',m.printer_id ? `${m.printer_id} (${config.printers[m.printer_id].backend})` : 'Monitor only'],['Detection','Existing default or saved detection settings; edit later in Configuration.'],['Notifications',Object.keys(m.alarms).filter(k=>m.alarms[k]).map(k=>({pc:'Desktop notifications',buzzer:'ESP32 buzzer',telegram:'Telegram'}[k]||k)).join(', ')||'None'],['Configuration',lifecycle?.message||'Not verified'],['Connectivity',checked()?'Fresh authenticated heartbeat verified.':'Fresh heartbeat verification required at Finish']];
    const dl=$('wizard-summary');dl.replaceChildren();for(const [key,value] of values){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=key;dd.textContent=value;dl.append(dt,dd);}
    $('wizard-completion').textContent='Finish applies saved settings and verifies connectivity. The wizard never starts a monitoring session automatically.';
  }
  function fillPrinter() {
    const m=config.monitors[monitorId()];
    const used=new Set(Object.entries(config.monitors).filter(([mid])=>mid!==monitorId()).map(([,v])=>v.printer_id).filter(Boolean));
    $('wizard-printer').replaceChildren(new Option('No printer — monitoring only',''),...Object.keys(config.printers).sort().filter(id=>!used.has(id)).map(id=>new Option(`${id} (${config.printers[id].backend})`,id)));
    $('wizard-printer').value=m.printer_id||'';
  }
  function showStep(next) {
    step=next;
    $('wizard-step-title').textContent=`Step ${step} of 6 — ${titles[step-1]}`;
    $('wizard-progress').value=step;
    $('wizard-device-title').textContent=device?`Device: ${device}`:'No device registered';
    for (const el of document.querySelectorAll('[data-step]')) el.hidden=Number(el.dataset.step)!==step;
    controls();
    // Focus is transferred only after the step's busy/inert state is cleared.

  }
  async function go(next) {
    await loadConfig();
    if (!device) throw new Error('Register a new device first.');
    if (next === 3) { await runtimeStatus(); renderVerification(); }
    if (next === 4) fillPrinter();
    if (next === 5) { const a=config.monitors[monitorId()].alarms; for(const k of ['pc','buzzer','telegram']) $('wizard-'+k).checked=a[k]; await getTelegram(); }
    if (next === 6) { await getCredential(); await getTelegram(); await runtimeStatus(); renderSummary(); }
    if (next === 2) { verification=null; showStep(2); message(''); $('wizard-retry-provision').hidden=await provision.mount(device);if(!$('wizard-retry-provision').hidden)message('Cannot load provisioning. Retry loading the device, or exit to Configuration.','error'); return; }
    provision.clearPassword();
    showStep(next); message('');
  }
  async function action(callback) {
    if (busy || accessoryBusy()) return;
    const previousStep = step, origin = document.activeElement;
    busy=true; controls(); message('');
    try { await callback(); } catch(e) { message(e.message,'error'); }
    finally {
      busy=false; controls();
      // Do not steal focus if the user moved to a different control during the request.
      if (document.activeElement === document.body || document.activeElement === origin || document.activeElement === $('wizard-step-title')) {
        if (step !== previousStep) $('wizard-step-title').focus();
        else if (origin && origin !== document.body && origin.isConnected && !origin.disabled && !origin.closest('[hidden], [inert]')) origin.focus();
        else $('wizard-step-title').focus();
      }
    }
  }
  const transitioning = s => ['starting','restarting','stopping'].includes(s.state);
  async function waitFor(target) {
    const deadline=Date.now()+240000;
    while(Date.now()<deadline) {
      system=await api('/api/v1/system/status');
      message(system.message || 'Waiting for backend operation…');
      if(target==='running' ? ready(system) : stopped(system)) return;
      if(!transitioning(system)) throw new Error((system.message||'Backend operation failed')+'. Open Dashboard diagnostics, resolve the problem and retry.');
      await sleep(1000);
    }
    throw new Error('Timed out waiting for backend '+target+'. Check Dashboard diagnostics before retrying.');
  }
  async function settle() {
    if(transitioning(system)) await waitFor(system.state==='stopping'?'stopped':'running');
    await runtimeStatus();
  }
  async function operate(op) {
    const interrupt = op !== 'start' && system.unit_active !== false;
    let confirmed = false;
    if(interrupt) {
      const sessions = system.active_sessions;
      const active = !Array.isArray(sessions) || sessions.length>0;
      if(!confirm(`${op==='stop'?'Stop':'Restart'} the monitoring backend? ${active?'Monitoring sessions are active or cannot be verified. ':''}This ends monitoring for ALL devices, not physical printing. Confirm only when safe.`)) throw new Error('Operation cancelled. No backend command sent.');
      // When no sessions were reported, don't silently authorize a newly started session.
      confirmed = active;
    }
    verification=null;
    await api('/api/v1/system/'+op,'POST',{confirm_interruption:confirmed});
    await waitFor(op==='stop'?'stopped':'running');
  }
  async function ensureApplied() {
    await runtimeStatus(); await settle();
    if(lifecycle.state==='invalid') throw new Error(lifecycle.message||'Saved configuration is invalid.');
    if(applied()) return;
    if(stopped(system) || (system.state==='failed' && system.unit_active===false && Array.isArray(system.active_sessions) && system.active_sessions.length===0)) await operate('start');
    else if(ready(system) && lifecycle.state==='pending') await operate('restart');
    else if(system.state==='failed' && system.unit_active===true) await operate('restart');
    else throw new Error((system.message||'Backend state unavailable')+'. Cannot establish applied settings. Check Dashboard diagnostics.');
    await runtimeStatus();
    if(!applied()) throw new Error('The saved configuration is not verified as applied for this device. Check Dashboard and retry.');
  }
  async function verify() {
    verification=null;
    await getCredential();
    if(!hasCredential()) throw new Error('No active device credential. Return to provisioning or Configuration.');
    await ensureApplied();
    verification=null;
    const generation=runtime.generation;
    message('Waiting at least 21 seconds for a fresh authenticated ESP32 heartbeat…');
    const result=await api(devicePath()+'/provisioning/verify','POST',{});
    await runtimeStatus();
    if(!applied()||runtime.generation!==generation) throw new Error('Backend or saved configuration changed during verification. Retry.');
    if(result.verified!==true) throw new Error(result.message||'No fresh authenticated heartbeat. Check Wi-Fi, device power and credentials.');
    verification={device,generation,ok:true};
    message(result.message||'Fresh authenticated ESP32 heartbeat received.','success');
    if(step===3) renderVerification();
  }
  async function ensureStopped() {
    await runtimeStatus(); await settle();
    if(stopped(system)) return;
    if(ready(system)||(system.state==='failed'&&system.unit_active===true)) await operate('stop');
    else throw new Error((system.message||'Backend shutdown cannot be verified')+'. Check Dashboard diagnostics before continuing.');
    await runtimeStatus();
    if(!stopped(system)) throw new Error('Backend shutdown is not verified. Do not disconnect printer cables. Retry from Dashboard.');
  }
  $('wizard-register').addEventListener('submit',e=>{e.preventDefault();action(async()=>{
    if(device) throw new Error('A device has already been registered in this wizard.');
    const id=$('wizard-new-device').value.trim();
    if(!/^[A-Za-z0-9_-]{1,64}$/.test(id))throw new Error('Enter a unique device ID using 1–64 letters, digits, underscores or hyphens.');
    await loadConfig();if(Object.hasOwn(config.devices,id))throw new Error('Device already registered. Use Configuration to edit it.');
    await api('/api/v1/devices','POST',{device_id:id});device=id;
    showStep(2);$('wizard-retry-provision').hidden=await provision.mount(device);if(!$('wizard-retry-provision').hidden)message('Cannot load provisioning. Retry loading the device, or exit to Configuration.','error');
  });});
  $('wizard-retry-provision').addEventListener('click',()=>action(async()=>{if(await provision.mount(device))$('wizard-retry-provision').hidden=true;else message('Cannot load provisioning. Retry or exit to Configuration.','error');}));
  $('wizard-provision-next').addEventListener('click',()=>action(async()=>{await getCredential();if(!hasCredential()&&!confirm('No active credential is configured. Continue with provisioning pending? Finish will require a verified connection.'))return;await go(3);}));
  $('wizard-verify3').addEventListener('click',()=>action(async()=>{try{await verify();}finally{if(runtime&&lifecycle&&system)renderVerification();}}));
  $('wizard-next3').addEventListener('click',()=>action(async()=>{
    await runtimeStatus();await getCredential();if((!hasCredential()||!checked())&&!confirm('Connectivity is not verified for the current backend. Continue with verification pending? Finish will still require a fresh heartbeat.'))return;
    await ensureStopped();await go(4);
  }));
  function backendMode(){const marlin=$('wizard-backend').value==='marlin';$('wizard-marlin').hidden=!marlin;$('wizard-marlin').disabled=!marlin;}
  $('wizard-backend').addEventListener('change',backendMode);backendMode();
  $('wizard-printer-form').addEventListener('submit',e=>{e.preventDefault();action(async()=>{
    const printer_id=$('wizard-printer-id').value.trim(),backend=$('wizard-backend').value, body={printer_id,backend};
    if(backend==='marlin')body.connection={serial_port:$('wizard-serial').value.trim(),baud_rate:Number($('wizard-baud').value)};
    await api('/api/v1/printers','POST',body);await loadConfig();fillPrinter();$('wizard-printer').value=printer_id;$('wizard-printer-id').value='';message('Printer registered. Save the association below.','success');
  });});
  $('wizard-associate').addEventListener('submit',e=>{e.preventDefault();action(async()=>{
    const selected=$('wizard-printer').value||null;
    await loadConfig();const old=config.monitors[monitorId()].printer_id;
    if(old!==selected&&old&&!confirm(`Change the saved printer association for ${device}?`))return;
    await api(monitorPath('printer'),'PATCH',{printer_id:selected});await go(5);
  });});
  const clearTelegram=()=>{$('wizard-bot').value='';$('wizard-chat').value='';};
  function discardTelegramDraft(){if(($('wizard-bot').value||$('wizard-chat').value)&&!confirm('Unsaved Telegram credentials will be discarded. Continue?'))return false;clearTelegram();return true;}
  $('wizard-telegram-form').addEventListener('submit',e=>{e.preventDefault();action(async()=>{try{await api('/api/v1/telegram/credentials','PATCH',{bot_token:$('wizard-bot').value,chat_id:$('wizard-chat').value});message('Telegram credentials saved.','success');await getTelegram();}finally{clearTelegram();}});});
  $('wizard-test-desktop').addEventListener('click',()=>action(async()=>{const result=await api('/api/v1/pc/test','POST',{});message(result.message,'success');}));
  $('wizard-test-telegram').addEventListener('click',()=>action(async()=>{const result=await api('/api/v1/telegram/test','POST',{});message(result.message,'success');}));
  $('wizard-alarms').addEventListener('submit',e=>{e.preventDefault();action(async()=>{
    if(!discardTelegramDraft())return;
    const alarms=Object.fromEntries(['pc','buzzer','telegram'].map(k=>[k,$('wizard-'+k).checked]));
    if(alarms.telegram){await getTelegram();if(!telegram)throw new Error('Configure Telegram credentials or deselect Telegram.');}
    await api(monitorPath('alarms'),'PATCH',alarms);await go(6);
  });});
  $('wizard-keep-alarms').addEventListener('click',()=>action(async()=>{if(discardTelegramDraft())await go(6);}));
  $('wizard-previous').addEventListener('click',()=>action(async()=>{if(step>2&&(step!==5||discardTelegramDraft()))await go(step-1);}));
  $('wizard-finish').addEventListener('click',()=>action(async()=>{
    await loadConfig();await getTelegram();
    if(config.monitors[monitorId()].alarms.telegram&&!telegram)throw new Error('Telegram credentials are missing. Return to Notifications or disable Telegram.');
    await verify();await loadConfig();await getCredential();await runtimeStatus();
    if(!hasCredential()||!checked())throw new Error('Final checks changed. Review Dashboard or retry Finish.');
    renderSummary();
    // Fresh generation and configuration checked by verify(); never start monitoring here.
    $('wizard-completion').textContent='Setup complete. Opening Dashboard…';
    location.assign('/dashboard');
  }));
  window.addEventListener('pagehide',clearTelegram);
  // Deliberately ignore old ?device=...&step=... URLs: this wizard registers new devices only.
  showStep(1);controls();
})();
