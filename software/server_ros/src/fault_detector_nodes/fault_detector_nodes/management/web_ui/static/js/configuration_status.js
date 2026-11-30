(() => {
  'use strict';
  const box=document.getElementById('configuration-lifecycle');if(!box)return;
  let busy=false;
  async function refresh(){if(busy||document.hidden)return;busy=true;try{
    const response=await fetch('/api/v1/config/status',{cache:'no-store',credentials:'same-origin'});
    if(response.status===401){location.replace('/login');return;}
    if(!response.ok)throw new Error('Configuration status unavailable');
    const data=await response.json();
    box.dataset.lifecycle=data.state;
    box.querySelector('[data-lifecycle-title]').textContent=({applied:'Settings applied',pending:'Saved changes pending',not_applied:'Backend stopped',unverified:'Applied settings unverified',invalid:'Invalid saved configuration'})[data.state]||'Configuration status';
    let detail=data.message;
    if(Number.isInteger(data.saved_device_count)) detail+=` Saved devices: ${data.saved_device_count}.`;
    if(Number.isInteger(data.applied_device_count)) detail+=` Applied devices: ${data.applied_device_count}.`;
    if(data.changed_sections?.length) detail+=' Changed: '+data.changed_sections.map(x=>x.replaceAll('_',' ')).join(', ')+'.';
    if(data.pending_devices?.length) detail+=' Waiting to apply: '+data.pending_devices.join(', ')+'.';
    box.querySelector('[data-lifecycle-detail]').textContent=detail;
  }catch(e){box.dataset.lifecycle='unverified';box.querySelector('[data-lifecycle-title]').textContent='Configuration status unavailable';box.querySelector('[data-lifecycle-detail]').textContent=e.message;}finally{busy=false;}}
  document.addEventListener('visibilitychange',refresh); window.addEventListener('fd-config-saved',refresh);
  refresh();setInterval(refresh,5000);
})();
