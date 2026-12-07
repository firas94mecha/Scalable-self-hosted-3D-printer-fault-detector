// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

(() => {
  'use strict';
  const box=document.getElementById('configuration-lifecycle');if(!box)return;
  const setup=document.getElementById('dashboard-setup');
  let busy=false;
  async function refresh(){if(busy||document.hidden)return;busy=true;try{
    const response=await fetch('/api/v1/config/status',{cache:'no-store',credentials:'same-origin'});
    if(response.status===401){location.replace('/login');return;}
    if(!response.ok)throw new Error('Configuration status unavailable');
    const data=await response.json();
    box.dataset.lifecycle=data.state;
    box.querySelector('[data-lifecycle-title]').textContent=({applied:'Settings applied',pending:'Saved changes pending',not_applied:'Backend stopped',unverified:'Applied settings unverified',invalid:'Invalid saved configuration'})[data.state]||'Configuration status';
    if(setup) setup.hidden=!(data.state !== 'invalid' && data.saved_device_count === 0 && !(data.applied_device_count > 0));
    let detail=(data.message || '').replace('Start the backend in System','Start the backend on the Dashboard').replace('Open System to apply.','Use the Dashboard backend controls to apply.');
    if(Number.isInteger(data.saved_device_count)) detail+=` Saved devices: ${data.saved_device_count}.`;
    if(Number.isInteger(data.applied_device_count)) detail+=` Applied devices: ${data.applied_device_count}.`;
    if(data.changed_sections?.length) detail+=' Changed: '+data.changed_sections.map(x=>x.replaceAll('_',' ')).join(', ')+'.';
    if(data.pending_devices?.length) detail+=' Waiting to apply: '+data.pending_devices.join(', ')+'.';
    box.querySelector('[data-lifecycle-detail]').textContent=detail;
  }catch(e){if(setup) setup.hidden=true;box.dataset.lifecycle='unverified';box.querySelector('[data-lifecycle-title]').textContent='Configuration status unavailable';box.querySelector('[data-lifecycle-detail]').textContent=e.message;}finally{busy=false;}}
  document.addEventListener('visibilitychange',refresh); window.addEventListener('fd-config-saved',refresh);
  refresh();setInterval(refresh,5000);
})();
