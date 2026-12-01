(() => {
  'use strict';
  const $=id=>document.getElementById(id), params=new URLSearchParams(location.search);
  const root=$('esp32-provisioning'), embedded=root.dataset.embedded==='true';
  let busy=false,probe=null,config=null,credential=null,ports=[];
  function setBusy(value){busy=value;root.dataset.busy=String(value);window.dispatchEvent(new Event('fd-provisioning-busy'));}
  const msg=(id,text,kind='info')=>{$(id).textContent=text;$(id).dataset.kind=kind;};
  async function api(url,body){let options={credentials:'same-origin',cache:'no-store'};if(body!==undefined){const {csrf_token}=await api('/csrf-token');options={...options,method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf_token},body:JSON.stringify(body)};}const r=await fetch(url,options);if(r.status===401){location.replace('/login');throw new Error('Sign in again');}const d=await r.json();if(!r.ok)throw new Error(d.error||'Request failed');return d;}
  const selectedPort=()=>ports.find(p=>p.port===$('provision-port').value);
  const reservationConfirmed=()=>Boolean(selectedPort()?.reserved_by?.length && $('confirm-reserved-port').checked);
  function update(){const device=$('provision-device').value,port=$('provision-port').value,confirmed=$('confirm-esp32').checked;
    const selected=selectedPort(), reserved=Boolean(selected?.reserved_by?.length);
    const allowed=Boolean(selected && selected.selectable && (!reserved || reservationConfirmed()));
    $('reservation-confirm-row').hidden=!(reserved && selected.selectable);
    $('reservation-confirm-row').style.display=reserved && selected.selectable?'':'none';
    $('confirm-reserved-port').disabled=busy||!reserved||!selected?.selectable;
    $('probe-button').disabled=busy||!device||!port||!confirmed||!allowed;
    $('provision-save').disabled=busy||!probe||probe.port!==port||probe.device!==device||!confirmed||!credential||!allowed;
    $('verify-device').disabled=embedded||busy||!device; $('refresh-ports').disabled=busy;
    $('provision-port').disabled=busy;$('provision-device').disabled=embedded||busy;$('confirm-esp32').disabled=busy;
    $('wifi-password').disabled=$('open-network').checked||busy;$('wifi-password').required=!$('open-network').checked;
  }
  function invalidate(){probe=null;msg('probe-status','Select the adapter and check the firmware.');update();}
  function resetConfirmations(){ $('confirm-esp32').checked=false; $('confirm-reserved-port').checked=false; }
  function showReservations(){const reserved=ports.filter(p=>p.reserved_by?.length);const notice=$('reservation-notice');notice.hidden=!reserved.length;notice.style.display=reserved.length?'':'none';notice.textContent=reserved.map(p=>`${p.port} is reserved by ${p.reserved_by.join(', ')}. ${p.selectable?'With ROS stopped, disconnect the listed printer(s), select the ESP32 and confirm the conflict. After saving, unplug this USB serial adapter before starting ROS.':'Stop the ROS backend safely, then refresh USB adapters.'}`).join(' ');}

  async function readCredential(){credential=null;const id=$('provision-device').value;if(!id){update();return false;}try{const result=await api(`/api/v1/devices/${encodeURIComponent(id)}/credentials`);if(id!==$('provision-device').value)return false;credential=result;$('rotate-credential').checked=false;msg('provision-message',result.configured?'Existing token: confirm replacement when provisioning.':'A new device token will be generated.');}catch(e){msg('provision-message',e.message,'error');}update();return credential!==null;}
  async function loadPorts(){setBusy(true);resetConfirmations();invalidate();try{const old=$('provision-port').value;const data=await api('/api/v1/provisioning/ports');ports=data.ports;$('provision-port').replaceChildren(new Option('Select USB adapter',''));for(const p of ports){const suffix=p.reserved_by?.length?` — reserved by ${p.reserved_by.join(', ')}${p.selectable?' (confirmation required)':' (blocked)'}`:'';const option=new Option(`${p.port} — ${p.description}${suffix}`,p.port);option.disabled=!p.selectable;$('provision-port').add(option);}if(ports.some(p=>p.port===old&&p.selectable))$('provision-port').value=old;else if(ports.length===1&&ports[0].selectable)$('provision-port').value=ports[0].port;showReservations();
    $('server-addresses').replaceChildren(...data.addresses.map(a=>{const o=document.createElement('option');o.value=a;return o;}));if(!$('server-host').value&&data.addresses.length===1)$('server-host').value=data.addresses[0];if(!$('server-port').value)$('server-port').value=data.receiver.port;
    if(!ports.length)msg('probe-status','No USB serial adapters detected. Connect ESP32 and refresh.');else if(!ports.some(p=>p.selectable))msg('probe-status','USB adapters detected but reserved. Stop the ROS backend safely and refresh.');
  }catch(e){ports=[];$('provision-port').replaceChildren(new Option('Select USB adapter',''));showReservations();msg('probe-status',e.message,'error');}finally{setBusy(false);update();}}
  async function initialize(target=null){
    if(busy)return false;
    setBusy(true);probe=null;credential=null;ports=[];$('provision-device').replaceChildren();$('provision-port').replaceChildren(new Option('Select USB adapter',''));resetConfirmations();showReservations();update();
    $('wifi-password').value='';$('wifi-ssid').value='';$('server-host').value='';$('server-port').value='';$('open-network').checked=false;$('replace-identity').checked=false;
    try{config=(await api('/api/v1/config')).config;const ids=Object.keys(config.devices).sort();
      if(embedded&&(!target||!ids.includes(target)))throw new Error('Registered wizard device no longer exists.');
      $('provision-device').replaceChildren(...(embedded?[target]:ids).map(id=>new Option(id,id)));
      if(!embedded&&ids.includes(params.get('device')))$('provision-device').value=params.get('device');
      const credentialLoaded=await readCredential();await loadPorts();return credentialLoaded;
    }catch(e){msg('probe-status',e.message,'error');return false;}finally{setBusy(false);update();}
  }
  window.FDESP32Provisioning={mount:initialize,isBusy:()=>busy,clearPassword:()=>{$('wifi-password').value='';}};
  $('refresh-ports').addEventListener('click',loadPorts);$('provision-port').addEventListener('change',()=>{resetConfirmations();invalidate();});$('provision-device').addEventListener('change',()=>{invalidate();readCredential();});$('confirm-esp32').addEventListener('change',invalidate);$('confirm-reserved-port').addEventListener('change',invalidate);$('open-network').addEventListener('change',()=>{if($('open-network').checked)$('wifi-password').value='';update();});
  $('probe-form').addEventListener('submit',async e=>{e.preventDefault();if(busy||$('probe-button').disabled)return;setBusy(true);probe=null;update();msg('probe-status','Checking firmware… Wi-Fi reconnect may delay responses.');try{const port=$('provision-port').value,device=$('provision-device').value;const d=(await api('/api/v1/provisioning/probe',{port,confirm_esp32:true,confirm_reserved_port:reservationConfirmed()})).device;probe={port,device,expected:d.device_id};$('wifi-ssid').value=d.wifi_ssid;if(d.server_host)$('server-host').value=d.server_host;if(d.server_port)$('server-port').value=d.server_port;msg('probe-status',`Compatible firmware. Stored configuration: ${d.nvs_valid?'valid':'not available'}\nPending identity: ${d.device_id||'(unassigned)'}\nWi-Fi SSID: ${d.wifi_ssid||'(unset)'}\nPassword: ${d.password_set?'set (not shown)':'not set'}\nToken: ${d.token_set?'set (not shown)':'not set'}`,'success');}catch(e){msg('probe-status',e.message,'error');}finally{setBusy(false);update();}});
  $('provision-form').addEventListener('submit',async e=>{e.preventDefault();if(busy||!probe||$('provision-save').disabled)return;const id=$('provision-device').value;
    if(credential?.configured&&!$('rotate-credential').checked){msg('provision-message','Confirm replacing the existing token.','error');return;}
    if(probe.expected&&probe.expected!==id&&!$('replace-identity').checked){msg('provision-message','Confirm replacing the physical device identity.','error');return;}
    if(!confirm('Save new settings to this ESP32? An existing server token will be replaced only after the firmware confirms SAVE. The ESP32 must be restarted afterward.'))return;
    const data={port:probe.port,confirm_esp32:true,confirm_reserved_port:reservationConfirmed(),wifi_ssid:$('wifi-ssid').value,wifi_password:$('wifi-password').value,open_network:$('open-network').checked,server_host:$('server-host').value,server_port:Number($('server-port').value),expected_device_id:probe.expected,replace_identity:$('replace-identity').checked,rotate_credential:$('rotate-credential').checked};
    setBusy(true);update();msg('provision-message','Saving all settings over serial. This can take several minutes; keep the cable connected.');try{const result=await api(`/api/v1/devices/${encodeURIComponent(id)}/provisioning`,data);msg('provision-message',result.message+(data.confirm_reserved_port?' Disconnect this USB serial adapter before starting ROS; power the ESP32 separately and reconnect only the correct printer serial adapter.':''),'success');probe=null;credential={configured:true,revoked:false};$('rotate-credential').checked=false;msg('probe-status','Configuration saved. Power-cycle ESP32-CAM.');}catch(e){msg('provision-message',e.message+' Restart the ESP32 and probe again before retrying.','error');probe=null;}finally{$('wifi-password').value='';setBusy(false);update();}});
  $('verify-device').addEventListener('click',async()=>{if(busy)return;setBusy(true);update();msg('verify-message','Waiting at least 21 seconds for a fresh authenticated heartbeat…');try{const d=await api(`/api/v1/devices/${encodeURIComponent($('provision-device').value)}/provisioning/verify`,{});msg('verify-message',d.message,d.verified?'success':'error');}catch(e){msg('verify-message',e.message,'error');}finally{setBusy(false);update();}});
  window.addEventListener('pagehide',()=>{$('wifi-password').value='';});if(!embedded)initialize();else update();
})();
