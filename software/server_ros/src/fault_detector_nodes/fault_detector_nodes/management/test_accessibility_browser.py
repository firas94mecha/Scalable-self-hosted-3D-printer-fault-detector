# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Optional UI-only Chromium checks; no Flask, ROS, hardware or real credentials.
Run in management with Playwright, Jinja2 and Chromium installed.
Uses the same mocked APIs as existing browser tests. Not a WCAG certification.
"""
import os
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse, unquote
from playwright.sync_api import sync_playwright
from test_configuration_cards_browser import ENV, ROOT
from test_printer_port_picker_browser import open_page
from test_quick_wizard_browser import FIXTURE, register, provision, step

WIDTHS = (1440, 1024, 768, 390, 320)
AUTH = ('dashboard', 'configuration', 'account', 'system', 'provisioning', 'wizard')


def static_page(browser, name):
    html = ENV.get_template(name + '.html').render()
    def css(path):
        return re.sub(r'@import url\("([^"\)]+)"\);', lambda m: css(path.parent / m[1]), path.read_text())
    html = re.sub(r'<link rel="stylesheet" href="([^"]+)">', lambda m: '<style>' + css(Path(unquote(urlparse(m[1]).path))) + '</style>', html)
    html = re.sub(r'<script src="[^"]+" defer></script>', '', html)
    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.set_content(html)
    return page


def no_overflow(page, name):
    for width in WIDTHS:
        page.set_viewport_size({'width': width, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), (name, width)
    # Text resizing, not a claim about browser zoom or complete WCAG conformance.
    page.set_viewport_size({'width': 640, 'height': 900})
    style = page.add_style_tag(content='html {font-size: 200% !important}')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), (name, '200% text at 640px')
    style.evaluate('el=>el.remove()')


def named_fields(page):
    missing = page.evaluate('''() => [...document.querySelectorAll('input,select,textarea')].filter(e => e.type!=='hidden' && e.getClientRects().length && !e.closest('[inert]') && !(e.labels?.length || e.getAttribute('aria-label') || e.getAttribute('aria-labelledby'))).map(e => e.id || e.name || e.outerHTML)''')
    assert not missing, missing


def skip(page):
    page.evaluate('document.activeElement.blur()')
    page.keyboard.press('Tab')
    assert page.locator('.fd-skip-link').evaluate('el=>document.activeElement===el')
    assert page.locator('.fd-skip-link').evaluate('el=>el.getBoundingClientRect().top>=0 && getComputedStyle(el).outlineStyle!=="none"')
    page.keyboard.press('Enter')
    assert page.locator('#main-content').evaluate('el=>document.activeElement===el')


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM_PATH') or shutil.which('chromium'), headless=True, args=['--no-sandbox'])
        for name in (*AUTH, 'login', 'setup'):
            page = static_page(browser, name)
            no_overflow(page, name)
            named_fields(page)
            if name in AUTH:
                skip(page)
            page.close()
        print('PASS eight page templates: five widths, 200% text at 640px, named visible inputs, six skip links')

        page = static_page(browser, 'dashboard')
        source = (ROOT / 'static/js/dashboard.js').read_text()
        source = re.sub(r'\binitialize\(\);\s*$', '', source)
        page.add_script_tag(content=source)
        page.evaluate('''() => { runtimeGeneration='g1'; for(let i=0;i<6;i++) {const id='camera-'+i+'-'+ 'long-'.repeat(10); const el=createMonitor('monitor'+i,{printer_id:'printer-'+i},{[id]:{monitor_id:'monitor'+i}},{['printer-'+i]:{backend:'marlin'}});document.getElementById('monitor-grid').append(el);} }''')
        assert page.locator('article[aria-label^="Monitoring device"]').count()==6
        assert page.get_by_role('button',name=re.compile('Start monitoring — camera-0-')).count()==1
        no_overflow(page,'dashboard six long device IDs')
        page.close()
        print('PASS six monitor cards with distinct accessible action names and long IDs at all sizes')

        page, errors = open_page(browser, 'configuration')
        page.wait_for_function("document.querySelectorAll('.device-config-card').length===2")
        assert page.get_by_role('form',name='Notifications — camera-02').count()==1
        assert page.get_by_role('button',name='Save detection — camera-01').count()==1
        assert page.get_by_role('link',name='Reprovision over USB — camera-02').count()==1
        page.locator('#printer-management').evaluate('el=>el.open=true')
        page.locator('#printer-backend').select_option('marlin')
        named_fields(page)
        no_overflow(page,'configuration with cards and Marlin selector')
        assert page.locator('.device-checks label').first.evaluate('el=>el.getBoundingClientRect().height>=44')
        assert page.locator('#printer-management > summary').evaluate('el=>el.getBoundingClientRect().height>=44')
        assert not errors, errors
        page.close()
        print('PASS device-specific configuration names, visible inputs, touch targets and populated layout')

        page, errors = open_page(browser, 'wizard', FIXTURE, capture_finish=True)
        # Use keyboard to submit and confirm focus follows the newly visible step.
        page.locator('#wizard-new-device').fill('keyboard-camera')
        page.locator('#wizard-new-device').press('Enter')
        step(page,2)
        page.wait_for_function("document.activeElement.id==='wizard-step-title'")
        named_fields(page)
        no_overflow(page,'wizard embedded provisioning')
        provision(page)
        page.wait_for_function("document.activeElement.id==='wizard-step-title'")
        page.locator('#wizard-associate button').focus()
        page.keyboard.press('Enter');step(page,4)
        page.wait_for_function("document.activeElement.id==='wizard-step-title'")
        page.locator('#wizard-keep-alarms').click();step(page,5)
        page.evaluate('failHeartbeat=true')
        page.locator('#wizard-finish').focus();page.keyboard.press('Enter')
        page.wait_for_function("document.getElementById('wizard-feedback').textContent.includes('No fresh authenticated heartbeat') && !document.querySelector('[data-step]:not([hidden])').inert")
        assert page.locator('#wizard-finish').evaluate('el=>document.activeElement===el')
        assert not errors, errors
        page.close()
        print('PASS wizard keyboard submission, focus after step changes and same-step verification')
        browser.close()

if __name__ == '__main__':
    run()
