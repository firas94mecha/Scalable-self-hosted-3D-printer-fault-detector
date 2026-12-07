# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Optional Chromium integration tests: actual templates, mock HTTP, no USB."""
import json, os, re, shutil
from pathlib import Path
from urllib.parse import urlparse, unquote
from playwright.sync_api import sync_playwright
from test_configuration_cards_browser import ENV, CONFIG, MOCK

A='/dev/serial/by-path/socket-a'; B='/dev/serial/by-path/socket-b'; ID='/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0'
INVENTORY={'applied_snapshot_available':True,'ports':[
 {'port':A,'aliases':[A,'/dev/ttyUSB0'],'device':'/dev/ttyUSB0','description':'CH340','saved_by':['printer01'],'applied_by':[]},
 {'port':B,'aliases':[B,ID,'/dev/ttyUSB1'],'device':'/dev/ttyUSB1','description':'CH340','saved_by':[],'applied_by':[]} ]}

def open_page(browser,name,extra_mock="",capture_finish=False):
    html=ENV.get_template(name+'.html').render();scripts=[]
    def path(uri):return Path(unquote(urlparse(uri).path))
    def css(p):return re.sub(r'@import url\("([^"\)]+)"\);',lambda m:css(p.parent/m[1]),p.read_text())
    html=re.sub(r'<link rel="stylesheet" href="([^"]+)">',lambda m:'<style>'+css(path(m[1]))+'</style>',html)
    def strip(m):scripts.append(path(m[1]).read_text());return ''
    html=re.sub(r'<script src="([^"]+)" defer></script>',strip,html)
    page=browser.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_content(html)
    page.evaluate('()=>{const CONFIG='+json.dumps(CONFIG)+';'+MOCK+';window.inventory='+json.dumps(INVENTORY)+''';window.discoveryFailure=false;window.verifyFailure=false;window.systemState={state:'stopped',unit_active:false,active_sessions:[]};window.confirm=()=>true;
      const baseFetch=window.fetch;window.fetch=async (url,options={})=>{
       if(url==='/api/v1/printer-ports'){calls.push({url,method:options.method||'GET'});return {ok:!discoveryFailure,status:discoveryFailure?503:200,json:async()=>discoveryFailure?{error:'USB discovery failed'}:structuredClone(inventory)};}
       if(url==='/api/v1/runtime/config')return {ok:true,json:async()=>({config:fixture,generation:'g1'})};
       if(url==='/api/v1/system/status')return {ok:true,json:async()=>structuredClone(systemState)};
       if(url==='/api/v1/printer-ports/verify'){calls.push({url,method:options.method,headers:options.headers,body:JSON.parse(options.body)});return {ok:!verifyFailure,status:verifyFailure?409:200,json:async()=>verifyFailure?{error:'No firmware response'}:{verified:true,firmware:'Marlin 2.1',machine_type:'Ender 3'}};}
       return baseFetch(url,options);
      };history.replaceState=()=>{}; }''')
    if extra_mock:page.evaluate("()=>{"+extra_mock+"}")
    for script in scripts:
        if capture_finish and "location.assign('/dashboard');" in script:
            # In restricted browsers no synthetic network origin is reachable. Record the exact navigation request.
            script=script.replace("location.assign('/dashboard');","window.wizardNavigation='/dashboard';")
        page.add_script_tag(content=script)
    return page,errors

def refresh(picker):
    picker.locator('[data-port-refresh]').click()
    picker.locator('[data-port-status]').filter(has_text='USB adapter(s) detected').wait_for()

def run():
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'),headless=True,args=['--no-sandbox'])
        page,errors=open_page(browser,'configuration')
        page.wait_for_function("document.getElementById('page-message').textContent.includes('configured')")
        page.locator('#printer-management').evaluate('(el)=>el.open=true')
        page.locator('#printer-backend').select_option('marlin')
        form=page.locator('#printer-form');picker=form.locator('[data-port-picker]');field=form.locator('[data-printer-port]')
        field.fill('/manual/disconnected');refresh(picker)
        assert field.input_value()=='/manual/disconnected'
        assert picker.locator('[data-port-options] option[value="'+A+'"]').evaluate('el=>el.disabled')
        assert not picker.locator('[data-port-options] option[value="'+B+'"]').evaluate('el=>el.disabled')
        assert picker.locator('[data-port-options] option').count()==3
        picker.locator('[data-port-options]').select_option(B);picker.locator('details').evaluate('(el)=>el.open=true');picker.locator('[data-port-alias]').select_option(ID);page.evaluate('window.confirm=()=>false');picker.locator('[data-port-use]').click();assert field.input_value()=='/manual/disconnected'
        page.evaluate('window.confirm=()=>true');picker.locator('[data-port-use]').click();assert field.input_value()==ID
        assert page.evaluate("calls.filter(c=>c.url==='/api/v1/printer-ports').every(c=>c.method==='GET')")
        print('PASS registration: discovery is read-only, reserved options disabled, explicit choice and cancellation')
        editor=page.locator('form[data-printer-edit][data-printer-id=printer01]');editor.locator('..').evaluate('(el)=>el.open=true');ep=editor.locator('[data-port-picker]');refresh(ep)
        assert not ep.locator('[data-port-options] option[value="'+A+'"]').evaluate('el=>el.disabled')
        ep.locator('[data-port-options]').select_option(A);assert editor.locator('.draft-discard').is_hidden()
        ep.locator('[data-port-use]').click();assert editor.locator('[data-printer-port]').input_value()==A;assert editor.locator('.draft-discard').is_visible();assert field.input_value()==ID
        print('PASS editor: own reservation selectable, draft only changes after copying, independent forms')
        # Guided detection: retain one baseline adapter; only the printer is added.
        original=INVENTORY
        page.evaluate('(v)=>{inventory={ports:[v.ports[0]],applied_snapshot_available:true}}',original)
        picker.locator('[data-port-detect]').click();picker.locator('[data-port-status]').filter(has_text='Baseline recorded').wait_for()
        picker.locator('[data-port-detect]').click();picker.locator('[data-port-status]').filter(has_text='No newly connected').wait_for();assert field.input_value()==ID
        page.evaluate('(v)=>inventory=v',original)
        picker.locator('[data-port-detect]').click();picker.locator('[data-port-status]').filter(has_text='Path selected').wait_for();assert field.input_value()==B
        assert picker.locator('[data-port-cancel]').is_hidden()
        print('PASS guided detection: no-change retry and single added adapter, preferred path selected')
        page.evaluate('inventory={ports:[],applied_snapshot_available:true}');picker.locator('[data-port-detect]').click();picker.locator('[data-port-status]').filter(has_text='Baseline recorded').wait_for()
        page.evaluate('(v)=>inventory=v',original);picker.locator('[data-port-detect]').click();picker.locator('[data-port-status]').filter(has_text='More than the intended').wait_for();assert field.input_value()==B
        print('PASS guided detection refuses ambiguous multiple changes')
        # Verification is explicitly confirmed and requires stopped backend.
        page.evaluate("systemState={state:'running',unit_active:true,active_sessions:[]}");picker.locator('[data-port-verify]').click();picker.locator('[data-port-verification]').filter(has_text='Stop the backend').wait_for()
        assert page.evaluate("calls.filter(c=>c.url==='/api/v1/printer-ports/verify').length")==0
        page.evaluate("systemState={state:'stopped',unit_active:false,active_sessions:[]};window.confirm=()=>false");picker.locator('[data-port-verify]').click();page.wait_for_timeout(150)
        assert page.evaluate("calls.filter(c=>c.url==='/api/v1/printer-ports/verify').length")==0
        page.evaluate('window.confirm=()=>true');picker.locator('[data-port-verify]').click();picker.locator('[data-port-verification]').filter(has_text='Firmware responded').wait_for()
        result=page.evaluate("calls.filter(c=>c.url==='/api/v1/printer-ports/verify').at(-1)");assert result['body']=={'port':B,'device':'/dev/ttyUSB1','printer_id':None,'baud_rate':250000,'confirm_idle_printer':True};assert result['headers']['X-CSRF-Token']=='test-csrf'
        form.locator('[name=baud_rate]').fill('115200');picker.locator('[data-port-verification]').filter(has_text='Not tested').wait_for()
        page.evaluate('verifyFailure=true');picker.locator('[data-port-verify]').click();picker.locator('[data-port-verification]').filter(has_text='No firmware response').wait_for()
        print('PASS verification: running blocked, cancellation safe, CSRF, exact path/baud, change invalidates result and failure shown')
        page.evaluate('inventory={ports:[],applied_snapshot_available:false}');picker.locator('[data-port-refresh]').click();picker.locator('[data-port-status]').filter(has_text='No USB serial adapters').wait_for();assert field.input_value()==B
        page.evaluate('discoveryFailure=true');picker.locator('[data-port-refresh]').click();picker.locator('[data-port-status]').filter(has_text='Manual entry remains available').wait_for();field.fill('/manual/fallback');assert field.input_value()=='/manual/fallback'
        for width in (320,390,768,1440):
            page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),width
        assert not errors,errors;page.close();print('PASS empty/error fallback and responsive layout')
        # Wizard-specific picker coverage now lives in test_quick_wizard_browser.py.
        browser.close()

if __name__=='__main__':run()
