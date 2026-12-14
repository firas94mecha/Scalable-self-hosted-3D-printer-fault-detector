# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Optional frontend-only Chromium integration check; requires playwright and Chromium.
Uses actual Jinja templates/assets, fake fetch, no production Flask or hardware.
Run from management: python test_configuration_cards_browser.py
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import json, os, shutil, re
from urllib.parse import urlparse, unquote
from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parent/'web_ui'
ENV=Environment(loader=FileSystemLoader(ROOT/'templates'),autoescape=select_autoescape(['html']))
ENV.globals['url_for']=lambda endpoint,filename:(ROOT/'static'/filename).as_uri()
MONITOR=lambda printer:{'printer_id':printer,'alarms':{'pc':True,'telegram':False,'buzzer':True},'detection':{'spaghetti':{'critical_spaghetti_confidence':0.8,'spaghetti_frame_buffer_size':5,'critical_spaghetti_count':3},'filament':{'filament_motion_timeout_ms':30000}}}
CONFIG={'schema_version':2,'devices':{'camera-01':{'monitor_id':'monitor01'},'camera-02':{'monitor_id':'monitor02'}},'monitors':{'monitor01':MONITOR('printer01'),'monitor02':MONITOR(None)},'printers':{'printer01':{'backend':'marlin','connection':{'serial_port':'/dev/ttyUSB0','baud_rate':250000}},'printer02':{'backend':'mock'}}}
MOCK='''window.fixture=CONFIG;window.calls=[];window.rejectNext=false;window.credentials={};window.telegramConfigured=false;
window.confirm=()=>true;
window.fetch=async (url,options={})=>{
 const method=options.method||'GET',body=options.body?JSON.parse(options.body):null;
 window.calls.push({url,method,body,headers:options.headers});
 const reply=(obj,status=200)=>({ok:status<400,status,json:async()=>structuredClone(obj)});
 if(url==='/session')return reply({authenticated:true,password_enabled:true});
 if(url==='/csrf-token')return reply({csrf_token:'test-csrf'});
 if(url==='/api/v1/config')return reply({config:window.fixture});
 if(url==='/api/v1/config/status')return reply({state:'pending',saved_device_count:Object.keys(fixture.devices).length,message:'Saved settings pending.'});
 if(url==='/api/v1/telegram/credentials'){
  if(method==='PATCH'){window.telegramConfigured=true;return reply({status:'updated',restart_required:true});}return reply({configured:window.telegramConfigured});
 }
 if(url==='/api/v1/telegram/test')return reply({message:'Test accepted'});
 const credential=url.match(/^\\/api\\/v1\\/devices\\/([^/]+)\\/credentials(?:\\/(rotate|revoke))?$/);
 if(credential){const id=credential[1],action=credential[2];const state=credentials[id]||{configured:false,revoked:false};if(method==='GET')return reply(state);
  credentials[id]={configured:true,revoked:action==='revoke'};return reply({...credentials[id],status:action==='revoke'?'revoked':'created',...(action==='revoke'?{}:{token:'dummy-one-time-token'})});}
 if(url==='/api/v1/printers'&&method==='POST'){const {printer_id,...p}=body;fixture.printers[printer_id]=p;return reply({status:'created',restart_required:true},201);}
 if(method==='PATCH'&&url.startsWith('/api/v1/printers/')){const id=url.split('/').pop();if(!Object.hasOwn(fixture.printers,id))return reply({error:'Unknown printer'},404);if(JSON.stringify(fixture.printers[id])!==JSON.stringify(body.expected))return reply({message:'Saved printer settings changed. Reload before editing again.'},409);const changed=JSON.stringify(fixture.printers[id])!==JSON.stringify(body.printer);fixture.printers[id]=body.printer;return reply({status:changed?'updated':'unchanged',restart_required:changed});}
 if(method==='DELETE'&&url.startsWith('/api/v1/printers/')){delete fixture.printers[url.split('/').pop()];return reply({status:'deleted',restart_required:true});}
 if(method==='DELETE'&&url.startsWith('/api/v1/devices/')){const id=url.split('/').pop();delete fixture.monitors[fixture.devices[id].monitor_id];delete fixture.devices[id];return reply({status:'deleted',restart_required:true});}
 const match=url.match(/^\\/api\\/v1\\/monitors\\/([^/]+)\\/(printer|alarms|detection)$/);
 if(match&&method==='PATCH'){
  if(window.rejectNext){window.rejectNext=false;return reply({error:'Simulated rejection'},409);}
  const m=fixture.monitors[match[1]];if(match[2]==='printer')m.printer_id=body.printer_id;else m[match[2]]=body;
  return reply({status:'updated',restart_required:true});
 }
 return reply({error:'Unsupported mock operation'},404);
};'''

def run():
 with TemporaryDirectory() as d, sync_playwright() as pw:
  # Render identical asset contents inline: works in restricted test environments.
  html=ENV.get_template('configuration.html').render()
  def local(uri): return Path(unquote(urlparse(uri).path))
  def css(path):
   return re.sub(r'@import url\("([^"\)]+)"\);',lambda m:css(path.parent/m[1]),path.read_text())
  html=re.sub(r'<link rel="stylesheet" href="([^"]+)">',lambda m:'<style>'+css(local(m[1]))+'</style>',html)
  scripts=[]
  def remove_script(m): scripts.append(local(m[1]).read_text());return ''
  html=re.sub(r'<script src="([^"]+)" defer></script>',remove_script,html)
  executable=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium') or shutil.which('chromium-browser')
  browser=pw.chromium.launch(executable_path=executable,headless=True,args=['--no-sandbox','--allow-file-access-from-files'])
  def open_page(config):
   page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.set_content(html);page.evaluate('()=>{const CONFIG='+json.dumps(config)+';'+MOCK+'}');
   for script in scripts: page.add_script_tag(content=script)
   page.wait_for_function("document.getElementById('page-message').textContent.includes('configured')")
   return page,errors
  page,errors=open_page(CONFIG);cards=page.locator('.device-config-card');assert cards.count()==2
  assert cards.nth(0).locator('h3').inner_text()=='camera-01';assert cards.nth(1).locator('h3').inner_text()=='camera-02'
  assert page.locator('.configuration-block').count()==4
  assert page.locator('.fd-header').count()==1
  assert cards.nth(1).locator('select option[value=printer01]').evaluate('(el)=>el.disabled')
  # Edit detection on A, save notifications on B. Draft A must survive refresh.
  a=cards.nth(0);b=cards.nth(1)
  a.locator('[name=confidence]').fill('0.65');b.locator('[name=pc]').uncheck();b.locator('[data-group=alarms] button[type=submit]').click()
  b.locator('[data-group=alarms] [data-feedback]').filter(has_text='Saved.').wait_for()
  page.wait_for_function("fixture.monitors.monitor02.alarms.pc===false && !document.querySelectorAll('[data-group=alarms] button[type=submit]')[1].disabled")
  assert a.locator('[name=confidence]').input_value()=='0.65'
  assert page.evaluate('fixture.monitors.monitor01.detection.spaghetti.critical_spaghetti_confidence')==0.8
  a.locator('[data-group=detection] button[type=submit]').click()
  page.wait_for_function("fixture.monitors.monitor01.detection.spaghetti.critical_spaghetti_confidence===0.65 && !document.querySelector('[data-group=detection] button[type=submit]').disabled")
  assert page.evaluate("calls.filter(c=>c.method==='PATCH').map(c=>c.url)")==['/api/v1/monitors/monitor02/alarms','/api/v1/monitors/monitor01/detection']
  assert page.evaluate("calls.filter(c=>c.method==='PATCH').every(c=>c.headers['X-CSRF-Token']==='test-csrf')")
  print('PASS per-device isolation, CSRF, unsaved draft retention')
  # Reject a save, preserve user's input, then discard explicitly.
  page.evaluate('rejectNext=true');a.locator('[name=confidence]').fill('0.55');a.locator('[data-group=detection] button[type=submit]').click();a.locator('[data-group=detection] [data-feedback]').filter(has_text='Simulated rejection').wait_for();assert a.locator('[name=confidence]').input_value()=='0.55';a.locator('[data-group=detection] .draft-discard').click();assert a.locator('[name=confidence]').input_value()=='0.65'
  # Invalid count never sent.
  n=page.evaluate('calls.filter(c=>c.method===\'PATCH\').length');a.locator('[name=count]').fill('99');a.locator('[data-group=detection] button[type=submit]').click();a.locator('[data-group=detection] [data-feedback]').filter(has_text='Critical count must not exceed frame buffer size.').wait_for();assert page.evaluate('calls.filter(c=>c.method===\'PATCH\').length')==n;a.locator('[data-group=detection] .draft-discard').click()
  print('PASS rejection, discard, detection validation')
  b.locator('[name=printer_id]').select_option('printer02');b.locator('[data-group=printer] button[type=submit]').click();page.wait_for_function("fixture.monitors.monitor02.printer_id==='printer02' && !document.querySelectorAll('[data-group=printer] button[type=submit]')[1].disabled")
  b.locator('[name=printer_id]').select_option('');b.locator('[data-group=printer] button[type=submit]').click();page.wait_for_function("fixture.monitors.monitor02.printer_id===null && !document.querySelectorAll('[data-group=printer] button[type=submit]')[1].disabled")
  assert page.locator('#credential-management').count()==0
  assert b.locator('[data-action=security]').count()==0
  assert b.locator('[data-action=provision]').get_attribute('href')=='/provisioning?device=camera-02'
  assert page.locator('#remove-device-select').is_visible();assert page.locator('#remove-printer-select').is_visible()
  print('PASS association, disassociation, direct provisioning link, removal panels')
  # No manual device-token controls or requests; Telegram retains its independent credentials.
  for id in ('credential-issue','credential-rotate','credential-revoke','credential-reveal'):
   assert page.locator('#'+id).count()==0
  assert page.evaluate("calls.every(c=>!c.url.startsWith('/api/v1/devices/')||!c.url.includes('/credentials'))")
  page.locator('#telegram-bot-token').fill('dummy-token');page.locator('#telegram-chat-id').fill('123');page.locator('#telegram-save-button').click();page.locator('#telegram-message').filter(has_text='saved successfully').wait_for();assert page.locator('#telegram-bot-token').input_value()=='';page.locator('#telegram-test-button').click();page.locator('#telegram-message').filter(has_text='Test accepted').wait_for()
  page.locator('#printer-management').evaluate('(el)=>el.open=true');page.locator('#new-printer-id').fill('printer03');page.locator('#printer-backend').select_option('mock');page.locator('#printer-form button[type=submit]').click();page.locator('#printer-message').filter(has_text='saved').wait_for();assert page.locator('#remove-printer-select option[value=printer03]').count()==1
  page.locator('#remove-printer-select').select_option('printer01');assert page.locator('#remove-printer-button').is_disabled()
  page.locator('#remove-printer-select').select_option('printer03');page.locator('#remove-printer-button').click();page.wait_for_function("!Object.hasOwn(fixture.printers,'printer03') && !document.querySelector('#remove-printer-select option[value=printer03]')")
  print('PASS manual tokens removed, Telegram save/test, printer registration/removal')
  editor=page.locator('.printer-edit-card').filter(has_text='printer01');editor.locator(':scope > summary').click();other=page.locator('.printer-edit-card').filter(has_text='printer02');other.locator(':scope > summary').click()
  editor.locator('[name=serial_port]').fill('/dev/serial/by-path/preview');other.locator('[name=backend]').select_option('none')
  a.locator('[name=confidence]').fill('0.61');other.locator('button[type=submit]').click();other.locator('[data-feedback]').filter(has_text='Printer settings saved').wait_for()
  assert editor.locator('[name=serial_port]').input_value()=='/dev/serial/by-path/preview';assert a.locator('[name=confidence]').input_value()=='0.61'
  editor.locator('button[type=submit]').click();editor.locator('[data-feedback]').filter(has_text='Printer settings saved').wait_for();assert page.evaluate("fixture.monitors.monitor01.printer_id==='printer01' && fixture.printers.printer01.connection.serial_port==='/dev/serial/by-path/preview'")
  assert '/dev/serial/by-path/preview' in a.locator('[data-field=printer-info]').inner_text()
  assert page.evaluate("calls.filter(c=>c.method==='PATCH'&&c.url==='/api/v1/printers/printer01').every(c=>c.headers['X-CSRF-Token']==='test-csrf' && c.body.expected.connection.serial_port==='/dev/ttyUSB0')")
  editor.locator('button[type=submit]').click();editor.locator('[data-feedback]').filter(has_text='No changes needed').wait_for()
  editor.locator('[name=baud_rate]').fill('115200');page.evaluate('fixture.printers.printer01.connection.baud_rate=57600');editor.locator('button[type=submit]').click();editor.locator('[data-feedback]').filter(has_text='Saved printer settings changed').wait_for();assert editor.locator('[name=baud_rate]').input_value()=='115200';editor.locator('.draft-discard').click();editor.locator('[data-feedback]').filter(has_text='Edits discarded').wait_for();assert editor.locator('[name=baud_rate]').input_value()=='57600'
  editor.locator('[name=backend]').select_option('none');assert editor.locator('[data-marlin-edit]').is_hidden();editor.locator('button[type=submit]').click();editor.locator('[data-feedback]').filter(has_text='Printer settings saved').wait_for();assert page.evaluate("fixture.printers.printer01.backend==='none' && !Object.hasOwn(fixture.printers.printer01,'connection') && fixture.monitors.monitor01.printer_id==='printer01'")
  editor.locator('[name=backend]').select_option('marlin');assert editor.locator('[data-marlin-edit]').is_visible();editor.locator('[name=serial_port]').fill('/dev/ttyUSB9');editor.locator('[name=baud_rate]').fill('250000');editor.locator('button[type=submit]').click();editor.locator('[data-feedback]').filter(has_text='Printer settings saved').wait_for();assert page.evaluate("fixture.printers.printer01.connection.serial_port==='/dev/ttyUSB9'")
  for w in [1440,390,320]:
   page.set_viewport_size({'width':w,'height':1000});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),f'printer editor overflow {w}'
  print('PASS existing printer edits, stale conflicts, no-op, backend transitions, independent drafts, narrow layout')
  page.locator('#printer-management').evaluate('(el)=>el.open=false')
  for w in [1440,1024,768,390,320]:
   page.set_viewport_size({'width':w,'height':1000});page.wait_for_timeout(80)
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),f'overflow {w}'
   if os.environ.get('FD_SCREENSHOTS') and w in [1440,390]: page.screenshot(path=str(Path(os.environ['FD_SCREENSHOTS'])/f'M13_Stage_4_configuration_{w}.png'),full_page=True)
  page.locator('#remove-device-select').select_option('camera-02');page.locator('#remove-device-button').click();page.wait_for_function("document.querySelectorAll('.device-config-card').length===1");assert page.evaluate("Object.hasOwn(fixture.printers,'printer01')")
  print('PASS removal refresh keeps other device and printer')
  assert not errors,errors
  print('PASS responsive 1440/1024/768/390/320 and no JS exceptions')
  page.close();empty={**CONFIG,'devices':{},'monitors':{},'printers':{}};page,errors=open_page(empty);assert page.locator('#device-config-empty').is_visible();assert page.locator('.device-config-card').count()==0;assert page.locator('#remove-device-button').is_disabled();assert not errors,errors
  print('PASS empty configuration')
  browser.close()
if __name__=='__main__':run()
