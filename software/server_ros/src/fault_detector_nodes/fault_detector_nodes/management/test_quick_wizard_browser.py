# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Chromium workflow regression with actual templates/JS and simulated API responses.
No Flask, ROS, real credentials or serial hardware. Run from management with
Playwright and Chromium installed. Server readiness and 21 s heartbeat timing
are simulated; physical integration is a separate acceptance check.
"""
import os, shutil
from playwright.sync_api import sync_playwright
from test_printer_port_picker_browser import open_page, refresh, B

FIXTURE=r'''
window.applied=null;window.generation=0;window.pendingOperation=null;
window.failStart=false;window.transitionReads=0;window.failStop=false;window.failHeartbeat=false;window.generationRace=false;
window.cancelInterrupt=false;window.prompts=[];window.holdProbe=false;
window.confirm=(text)=>{prompts.push(text);return !(cancelInterrupt && /Stop the monitoring backend|Restart the monitoring backend/.test(text));};
window.systemState={state:'stopped',unit_active:false,active_sessions:[],ready:false,message:'Stopped'};
const originalFetch=window.fetch;
window.fetch=async (url,options={})=>{
 const method=options.method||'GET',body=options.body?JSON.parse(options.body):null;
 const reply=(obj,status=200)=>({ok:status<400,status,json:async()=>structuredClone(obj)});
 const record=()=>calls.push({url,method,body,headers:options.headers});
 if(url==='/api/v1/devices'&&method==='POST'){
  record();const id=body.device_id;if(Object.hasOwn(fixture.devices,id))return reply({error:'Duplicate'},409);
  fixture.devices[id]={monitor_id:'new-monitor'};fixture.monitors['new-monitor']={printer_id:null,alarms:{pc:false,telegram:false,buzzer:true},detection:{spaghetti:{critical_spaghetti_confidence:0.8,spaghetti_frame_buffer_size:5,critical_spaghetti_count:3},filament:{filament_motion_timeout_ms:15000}}};return reply({monitor_id:'new-monitor'},201);
 }
 if(url==='/api/v1/provisioning/ports')return reply({ports:[{port:'/dev/ttyUSB9',description:'ESP32 test',reserved_by:[],selectable:true}],addresses:['192.0.2.10'],receiver:{port:8080}});
 if(url==='/api/v1/provisioning/probe'){record();if(holdProbe)await new Promise(r=>window.releaseProbe=r);return reply({device:{device_id:'',wifi_ssid:'TestWifi',server_host:'192.0.2.10',server_port:8080,nvs_valid:false,password_set:false,token_set:false}});}
 if(url.match(/^\/api\/v1\/devices\/[^/]+\/provisioning$/)){record();credentials[url.split('/')[4]]={configured:true,revoked:false};return reply({status:'saved',message:'Configuration and server credential saved. Power-cycle ESP32.'});}
 if(url==='/api/v1/config/status')return reply({state:!applied?'not_applied':JSON.stringify(applied)===JSON.stringify(fixture)?'applied':'pending',message:'Configuration state'});
 if(url==='/api/v1/runtime/config')return reply({config:applied,generation:applied?'g'+generation:null,state:systemState.state});
 if(url==='/api/v1/system/status'){
  if(pendingOperation&&transitionReads>0){transitionReads--;return reply(systemState);}
  if(pendingOperation){const op=pendingOperation;pendingOperation=null;
   if(op==='stop'&&failStop){systemState={state:'failed',unit_active:false,active_sessions:[],ready:false,message:'Shutdown verification failed'};applied=null;}
   else if(op!=='stop'&&failStart){systemState={state:'failed',unit_active:false,active_sessions:[],ready:false,message:'Startup failed'};applied=null;}
   else if(op==='stop'){systemState={state:'stopped',unit_active:false,active_sessions:[],ready:false,message:'Stopped'};applied=null;}
   else{generation++;applied=structuredClone(fixture);systemState={state:'running',unit_active:true,ready:true,generation:'g'+generation,active_sessions:[],message:'Ready'};}
  }return reply(systemState);
 }
 if(url.match(/^\/api\/v1\/system\/(start|stop|restart)$/)){
  record();const op=url.split('/').pop();if(op!=='start'&&systemState.active_sessions?.length&&!body.confirm_interruption)return reply({error:'Confirmation required'},409);
  pendingOperation=op;systemState={state:op==='start'?'starting':op==='stop'?'stopping':'restarting',ready:false,message:'Operation in progress'};return reply({status:'accepted'},202);
 }
 if(url.endsWith('/provisioning/verify')){record();if(generationRace){generation++;systemState.generation='g'+generation;}
  return reply({verified:!failHeartbeat,message:failHeartbeat?'No fresh authenticated heartbeat. Check Wi-Fi.':'Fresh authenticated ESP32 heartbeat received.'});}
 return originalFetch(url,options);
};
'''

def step(page,n):
    page.locator('#wizard-step-title').filter(has_text=f'Step {n} of 5').wait_for()
    page.wait_for_function("!document.querySelector('[data-step]:not([hidden])').inert")

def feedback(page,text):
    page.locator('#wizard-feedback').filter(has_text=text).wait_for()
    page.wait_for_function("!document.querySelector('[data-step]:not([hidden])').inert")

def register(page,id='new-camera'):
    page.locator('#wizard-new-device').fill(id);page.locator('#wizard-register button').click();step(page,2)
    page.wait_for_function("document.getElementById('provision-device').value==='"+id+"' && !document.getElementById('wizard-provision-next').disabled")

def provision(page,delayed=False,advance=True):
    page.locator('#confirm-esp32').check()
    if delayed:page.evaluate('holdProbe=true')
    page.locator('#probe-button').click()
    if delayed:
        page.wait_for_function('typeof releaseProbe==="function"');assert page.locator('#wizard-provision-next').is_disabled();page.evaluate('releaseProbe()')
    page.locator('#probe-status').filter(has_text='Compatible firmware').wait_for()
    page.locator('#wifi-password').fill('dummy-password');page.locator('#provision-save').click()
    page.locator('#provision-message').filter(has_text='Configuration and server credential saved').wait_for()
    assert page.locator('#wifi-password').input_value()==''
    assert 'disconnect its USB programming adapter' in page.locator('#provision-message').inner_text()
    if advance:page.locator('#wizard-provision-next').click();step(page,3)

def ops(page):return page.evaluate("calls.filter(c=>c.method==='POST' && /^\\/api\\/v1\\/system\\//.test(c.url)).map(c=>c.url.split('/').pop())")
def verified(page):return page.evaluate("calls.filter(c=>c.url.endsWith('/provisioning/verify')).length")

def run():
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
        page,errors=open_page(browser,'wizard',FIXTURE,capture_finish=True)
        assert page.locator('[data-step]').count()==5
        assert page.locator('#wizard-verify3, #wizard-next3').count()==0
        assert not page.locator('#wizard-existing').count()
        assert not page.locator('#wizard-detection').count()
        page.locator('#wizard-new-device').fill('camera-01');page.locator('#wizard-register button').click();feedback(page,'Device already registered');assert page.locator('[data-step="1"]').is_visible()
        register(page);assert page.locator('#provision-device').is_disabled();assert page.locator('#verify-device').count()==0;assert page.locator('#probe-button').is_disabled();assert page.locator('#provision-save').is_disabled()
        provision(page,True);assert not errors,errors
        print('PASS new-only registration, fixed embedded device, confirmation, busy guard, password cleared')
        assert ops(page)==[] and verified(page)==0
        print('PASS stopped backend stays stopped until Finish; no intermediate heartbeat')
        page.locator('#wizard-backend').select_option('marlin');picker=page.locator('#wizard-printer-form [data-port-picker]');refresh(picker);picker.locator('[data-port-options]').select_option(B);picker.locator('[data-port-use]').click();assert page.locator('#wizard-serial').input_value()==B
        page.locator('#wizard-printer-id').fill('printer03');page.locator('#wizard-printer-form button[type=submit]').click();feedback(page,'Printer registered');assert page.locator('#wizard-printer').input_value()=='printer03'
        page.locator('#wizard-associate button').click();step(page,4);assert page.evaluate("fixture.monitors['new-monitor'].printer_id")=='printer03';assert page.evaluate("fixture.printers.printer03.connection.serial_port")==B
        page.locator('#wizard-telegram').check();page.locator('#wizard-alarms button').click();feedback(page,'Configure Telegram credentials');page.locator('[data-step="4"] details').evaluate('(el)=>el.open=true');page.locator('#wizard-bot').fill('dummy-token');page.locator('#wizard-chat').fill('123');page.locator('#wizard-telegram-form button').click();feedback(page,'Telegram credentials saved');assert page.locator('#wizard-bot').input_value()=='';page.locator('#wizard-test-telegram').click();feedback(page,'Test accepted');page.locator('#wizard-alarms button').click();step(page,5);assert page.evaluate("fixture.monitors['new-monitor'].alarms.telegram") is True;assert page.evaluate("fixture.monitors['new-monitor'].detection.filament.filament_motion_timeout_ms")==15000
        page.evaluate('failStart=true');page.locator('#wizard-finish').click();feedback(page,'Startup failed');step(page,5);assert verified(page)==0
        page.evaluate('failStart=false;failHeartbeat=true');page.locator('#wizard-finish').click();feedback(page,'No fresh authenticated heartbeat');step(page,5);assert verified(page)==1
        page.evaluate('failHeartbeat=false;generationRace=true');page.locator('#wizard-finish').click();feedback(page,'Backend or saved configuration changed');step(page,5);assert verified(page)==2
        print('PASS printer selection, association, notification guard, startup failure, heartbeat failure and generation race remain on Finish')
        assert page.evaluate('window.wizardNavigation || null') is None
        page.evaluate('generationRace=false');page.locator('#wizard-finish').click();page.wait_for_function("window.wizardNavigation==='/dashboard'");assert verified(page)==3
        assert ops(page)==['start','start']  # first startup failed; retry starts once, then reuses backend
        assert page.evaluate("calls.filter(c=>c.method!=='GET').every(c=>!c.url.includes('/monitoring/')&&!c.url.includes('/resume'))");assert not errors,errors;page.close()
        print('PASS retry succeeds and requests Dashboard navigation only after fresh verification')
        page,errors=open_page(browser,'wizard',FIXTURE,capture_finish=True);register(page);provision(page,advance=False)
        page.evaluate("generation=1;applied=structuredClone(fixture);systemState={state:'running',unit_active:true,ready:true,generation:'g1',active_sessions:['monitor01'],message:'Ready'};cancelInterrupt=true")
        page.locator('#wizard-provision-next').click();feedback(page,'Operation cancelled');step(page,2);assert ops(page)==[]
        page.evaluate('cancelInterrupt=false;failStop=true');page.locator('#wizard-provision-next').click();feedback(page,'Shutdown verification failed');step(page,2);assert verified(page)==0
        assert page.evaluate("calls.filter(c=>c.url==='/api/v1/system/stop').at(-1).body.confirm_interruption") is True
        assert not errors,errors;page.close();print('PASS active interruption cancellation and confirmed shutdown failure block printer step')
        page,errors=open_page(browser,'wizard',FIXTURE,capture_finish=True);register(page);provision(page,advance=False)
        page.evaluate("generation=1;applied=structuredClone(fixture);systemState={state:'running',unit_active:true,ready:true,generation:'g1',active_sessions:[],message:'Ready'};transitionReads=1")
        page.locator('#wizard-provision-next').click();step(page,3);assert ops(page)==['stop'] and verified(page)==0
        assert page.evaluate("calls.filter(c=>c.url==='/api/v1/system/stop').at(-1).body.confirm_interruption") is False
        page.locator('#wizard-associate button').click();step(page,4);page.locator('#wizard-keep-alarms').click();step(page,5)
        page.evaluate("failHeartbeat=true");page.locator('#wizard-finish').click();feedback(page,'No fresh authenticated heartbeat');step(page,5)
        page.locator('#wizard-previous').click();step(page,4);page.locator('#wizard-previous').click();step(page,3)
        assert ops(page)==['stop','start','stop'] and verified(page)==1
        assert not errors,errors;page.close();print('PASS safe stop on forward/back navigation, no redundant verification')
        page,errors=open_page(browser,'wizard',FIXTURE,capture_finish=True);register(page);page.locator('#wizard-provision-next').click();step(page,3);assert len(page.evaluate('prompts'))>=1
        page.locator('#wizard-associate button').click();step(page,4);page.locator('#wizard-keep-alarms').click();step(page,5);page.locator('#wizard-finish').click();feedback(page,'No active device credential');assert ops(page)==[];assert not errors,errors
        for width in (320,390,768,1024,1440):
            page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),width
        page.close();print('PASS explicit pending skip, monitor-only association, missing credential blocks Finish, responsive summary')
        page,errors=open_page(browser,'wizard',FIXTURE,capture_finish=True);register(page);provision(page)
        page.locator('#wizard-associate button').click();step(page,4);page.locator('#wizard-keep-alarms').click();step(page,5)
        page.evaluate("generation=1;applied=structuredClone(fixture);delete applied.devices['new-camera'];delete applied.monitors['new-monitor'];systemState={state:'running',unit_active:true,ready:true,generation:'g1',active_sessions:[],message:'Ready'}")
        page.locator('#wizard-finish').click();page.wait_for_function("window.wizardNavigation==='/dashboard'");assert ops(page)==['restart'];assert verified(page)==1;assert page.evaluate("calls.find(c=>c.url==='/api/v1/system/restart').body.confirm_interruption") is False
        assert not errors,errors;page.close();print('PASS pending saved device triggers restart only at Finish')
        page,errors=open_page(browser,'wizard',FIXTURE,capture_finish=True);register(page);provision(page)
        page.locator('#wizard-associate button').click();step(page,4);page.locator('#wizard-keep-alarms').click();step(page,5)
        assert ops(page)==[] and verified(page)==0
        page.locator('#wizard-finish').click();page.wait_for_function("window.wizardNavigation==='/dashboard'")
        assert ops(page)==['start'] and verified(page)==1
        assert not errors,errors;page.close();print('PASS normal setup starts backend once and verifies heartbeat once')
        # Standalone maintenance continues to use the same component, with editable registered-device selector.
        page,errors=open_page(browser,'provisioning',FIXTURE);page.wait_for_function("document.getElementById('provision-device').options.length===2 && !document.getElementById('refresh-ports').disabled")
        assert not page.locator('#provision-device').is_disabled();assert page.locator('#verify-device').count()==0
        assert page.locator('#esp32-provisioning section.panel').count()==2
        assert 'power-cycle the ESP32' in page.locator('#esp32-provisioning').inner_text()
        # Reprovisioning an existing device still requires explicit credential replacement.
        page.evaluate("credentials['camera-02']={configured:true,revoked:false}")
        page.locator('#provision-device').select_option('camera-02')
        page.locator('#provision-message').filter(has_text='Existing token').wait_for()
        page.locator('#confirm-esp32').check();page.locator('#probe-button').click()
        page.locator('#probe-status').filter(has_text='Compatible firmware').wait_for()
        page.locator('#wifi-password').fill('dummy-password');page.locator('#provision-save').click()
        page.locator('#provision-message').filter(has_text='Confirm replacing the existing token').wait_for()
        assert page.evaluate("calls.every(c=>c.url!=='/api/v1/devices/camera-02/provisioning')")
        page.locator('#rotate-credential').check();page.locator('#provision-save').click()
        page.locator('#provision-message').filter(has_text='Configuration and server credential saved').wait_for()
        assert page.evaluate("calls.find(c=>c.url==='/api/v1/devices/camera-02/provisioning').body.rotate_credential===true")
        assert verified(page)==0;assert not errors,errors;page.close();browser.close()
        print('PASS two-section standalone provisioning, explicit credential replacement, no duplicate verification')

if __name__=='__main__':run()
