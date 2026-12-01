(() => {
  'use strict';
  const sections={devices:['Devices','Register and provision ESP32-CAM clients. Monitoring settings are created automatically.'],
    printers:['Printers','Optional printer control and device associations. Monitor-only operation is supported.'],
    detection:['Detection','Adjust fault detection for the selected device. Changes are saved until applied.'],
    notifications:['Notifications','Choose per-device alarm channels and manage shared Telegram credentials.']};
  const requested=new URLSearchParams(location.search).get('section');
  const selected=Object.hasOwn(sections,requested)?requested:'devices';
  for (const link of document.querySelectorAll('[data-config-tab]')) {
    if (link.dataset.configTab === selected) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  document.getElementById('config-section-title').textContent=sections[selected][0];
  document.getElementById('config-section-subtitle').textContent=sections[selected][1];
  for(const panel of document.querySelectorAll('[data-section]'))panel.hidden=!panel.dataset.section.split(' ').includes(selected);
  for(const column of document.querySelectorAll('[data-removal-section]'))column.hidden=column.dataset.removalSection!==selected;
})();
