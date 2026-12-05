"""Frontend contracts for rendered Jinja pages (no ROS or hardware required)."""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
from jinja2 import Environment, FileSystemLoader, select_autoescape
import re
import unittest

ROOT = Path(__file__).resolve().parent / 'web_ui'
ENV = Environment(loader=FileSystemLoader(ROOT / 'templates'), autoescape=select_autoescape(['html']))
ENV.globals['url_for'] = lambda endpoint, filename: '/static/' + filename
AUTH_PAGES = ('dashboard', 'configuration', 'account', 'system', 'provisioning', 'wizard')

class Page(HTMLParser):
    def __init__(self, name):
        super().__init__()
        self.ids, self.assets, self.sections, self.nav_links = [], [], [], []
        self.in_nav = False
        self.active_links = []
        self.text = ENV.get_template(name + '.html').render()
        self.feed(self.text)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a: self.ids.append(a['id'])
        if 'data-section' in a: self.sections.extend(a['data-section'].split())
        if tag == 'script' and a.get('src'): self.assets.append(a['src'])
        if tag == 'link' and a.get('rel') == 'stylesheet': self.assets.append(a['href'])
        if tag == 'nav' and a.get('aria-label') == 'Main navigation': self.in_nav = True
        if tag == 'a' and self.in_nav:
            self.nav_links.append(a['href'])
            if a.get('aria-current') == 'page': self.active_links.append(a['href'])
    def handle_endtag(self, tag):
        if tag == 'nav': self.in_nav = False

class FrontendTests(unittest.TestCase):
    def test_unique_ids_and_local_assets(self):
        for name in (*AUTH_PAGES, 'login', 'setup'):
            page = Page(name)
            with self.subTest(page=name):
                self.assertEqual(len(page.ids), len(set(page.ids)), Counter(page.ids))
                for asset in page.assets:
                    self.assertTrue(asset.startswith('/static/'), asset)
                    self.assertTrue((ROOT / 'static' / asset.removeprefix('/static/')).is_file(), asset)
                for asset in page.assets:
                    if asset.endswith('.css'):
                        text = (ROOT / 'static' / asset.removeprefix('/static/')).read_text()
                        if asset.endswith('unified-v2-configuration-page.css'):
                            self.assertIn('@import url("unified-v2-configuration.css")',text)
                            text=(ROOT/'static/css/unified-v2-configuration.css').read_text()
                        self.assertIn('@import url("unified-v2-common.css")', text)
    def test_layout_assets_are_version_isolated(self):
        # Do not let a cached pre-unification template load new-layout CSS/JS.
        css = ROOT / 'static/css'
        self.assertIn('.brand-mark svg', (css/'dashboard.css').read_text())
        self.assertIn('.dash-header', (css/'dashboard.css').read_text())
        self.assertIn('.page-header', (css/'configuration.css').read_text())
        self.assertIn('.admin-nav', (css/'admin.css').read_text())
        self.assertIn('.dash-nav, .page-nav, .admin-nav', (ROOT/'static/js/admin_navigation.js').read_text())
        for name in (*AUTH_PAGES, 'login', 'setup'):
            with self.subTest(page=name):
                page = Page(name)
                for asset in page.assets:
                    if asset.endswith('.css'):
                        self.assertIn('/css/unified-v2-', asset)
                    if 'admin_navigation.js' in asset or 'configuration_sections.js' in asset:
                        self.assertIn('/js/unified-v2-', asset)
                self.assertIn('width="29" height="29" viewBox="0 0 36 36"', page.text)

    def test_configuration_forms_preserved(self):
        page = Page('configuration')
        for identifier in ('device-title','printer-form','device-config-template','device-config-list','telegram-credentials-form',
                           'remove-device-select','remove-printer-select','configuration-lifecycle','printer-management','printer-edit-template'):
            self.assertIn(identifier, page.ids)
        self.assertEqual(page.sections, [])
        self.assertIn('href="/wizard"', page.text)
        for group in ('printer','alarms','detection'):
            self.assertIn(f'data-group="{group}"', page.text)
        for field in ('printer_id','pc','telegram','buzzer','confidence','buffer','count','timeout'):
            self.assertIn(f'name="{field}"',page.text)
        self.assertIn('/static/js/configuration-v6.js',page.assets)
        self.assertNotIn('/static/js/configuration.js',page.assets)
    def test_shared_printer_port_picker(self):
        for name, count in (('configuration', 2), ('wizard', 1)):
            page = Page(name)
            self.assertEqual(page.text.count('data-port-picker>'), count)
            self.assertEqual(page.assets.count('/static/js/printer-port-picker-v2.js'), 1)
            self.assertIn('data-printer-port', page.text)

    def test_quick_wizard_shares_provisioning(self):
        wizard, maintenance = Page('wizard'), Page('provisioning')
        self.assertEqual(re.findall(r'data-step="(\d+)"',wizard.text), list('12345'))
        self.assertNotIn('wizard-existing',wizard.ids)
        self.assertNotIn('wizard-select',wizard.ids)
        self.assertNotIn('wizard-detection',wizard.ids)
        self.assertNotIn('wizard-apply3',wizard.ids)
        self.assertNotIn('wizard-verify7',wizard.ids)
        self.assertNotIn('wizard-apply7',wizard.ids)
        self.assertLess(wizard.text.index('id="wizard-printer-form"'),wizard.text.index('id="wizard-associate"'))
        for page in (wizard,maintenance):
            self.assertIn('/static/js/provisioning-v3.js',page.assets)
            for id in ('probe-form','provision-form','confirm-esp32','confirm-reserved-port','rotate-credential','replace-identity','provision-save'):
                self.assertIn(id,page.ids)
        self.assertIn('/static/js/quick-wizard.js',wizard.assets)
        self.assertIn('data-embedded="true"',wizard.text)
        self.assertIn('data-embedded="false"',maintenance.text)

    def test_simplified_device_security(self):
        page = Page('configuration')
        for identifier in ('credential-management','security-device','credential-issue','credential-rotate','credential-revoke','credential-reveal'):
            self.assertNotIn(identifier,page.ids)
        self.assertIn('data-action="provision"',page.text)
        self.assertNotIn('data-action="security"',page.text)
        for name in ('wizard','provisioning'):
            page = Page(name)
            self.assertNotIn('verify-device',page.ids)
            self.assertNotIn('verify-message',page.ids)
            self.assertNotIn('3. Restart the ESP32',page.text)
            self.assertIn('power-cycle the ESP32',page.text)
            self.assertIn('unplug it before starting ROS',page.text)
            self.assertIn('rotate-credential',page.ids)
        wizard=Page('wizard')
        self.assertNotIn('wizard-verify3',wizard.ids)
        self.assertNotIn('wizard-next3',wizard.ids)
        self.assertIn('Step 1 of 5',wizard.text)
        self.assertIn('wizard-finish',wizard.ids)
    def test_device_first_labels_and_generation(self):
        config = (ROOT/'static/js/configuration-v6.js').read_text(); dash = (ROOT/'static/js/dashboard.js').read_text()
        self.assertIn('deviceLabel', config); self.assertIn('makeCard(id,mid)', config)
        self.assertIn('encodeURIComponent(card.monitorId)', config)
        self.assertIn('state.generation', dash); self.assertIn('X-ROS-Generation', dash)
        self.assertIn('deviceId || "Unknown device"', dash)
    def test_common_navigation(self):
        for name in AUTH_PAGES:
            page = Page(name)
            with self.subTest(page=name):
                self.assertIn("{% extends 'base.html' %}", (ROOT/'templates'/f'{name}.html').read_text())
                self.assertEqual(page.nav_links, ['/dashboard','/configuration','/account'])
                current = '/dashboard' if name in ('dashboard','system') else '/account' if name=='account' else '/configuration'
                self.assertEqual(page.active_links, [current])
                self.assertEqual(page.assets.count('/static/js/unified-v2-admin_navigation.js'), 1)
                self.assertIn('id="fd-logout"', page.text)
                self.assertEqual(page.text.count('class="fd-header"'), 1)
                self.assertEqual(page.text.count('class="fd-shell"'), 1)
                self.assertEqual(page.text.count('class="fd-footer"'), 1)
        self.assertNotIn('href="/system"', Page('dashboard').text)
        for name in ('configuration','wizard','provisioning'):
            self.assertIn('href="/dashboard#backend-management"', Page(name).text)
        for name in ('login','setup'):
            self.assertEqual(Page(name).nav_links, [])
    def test_critical_controls_preserved(self):
        for name, ids in {'dashboard':('monitor-card-template','refresh-button','poll-indicator','monitor-grid','backend-management','system-start','system-stop','system-restart','system-command','configuration-lifecycle'),
                          'system':('system-start','system-stop','system-restart','system-command'),
                          'account':('change-form','disable-form','enable-form','account-logout'),
                          'wizard':('wizard-register','wizard-progress','wizard-finish'),
                          'provisioning':('probe-form','provision-device','provision-save')}.items():
            for identifier in ids: self.assertIn(identifier, Page(name).ids)

if __name__ == '__main__': unittest.main(verbosity=2)
