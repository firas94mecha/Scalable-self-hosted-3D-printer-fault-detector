"""Static frontend contracts; browser rendering and interactions still need manual tests."""
from pathlib import Path
from html.parser import HTMLParser
from collections import Counter
import re
import unittest

ROOT=Path(__file__).resolve().parent/'web_ui'
class Page(HTMLParser):
    def __init__(self,path):
        super().__init__();self.ids=[];self.scripts=[];self.sections=[];self.text=path.read_text(encoding='utf-8');self.feed(self.text)
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if 'id' in a:self.ids.append(a['id'])
        if 'data-section' in a:self.sections.extend(a['data-section'].split())
        if tag=='script' and a.get('src'):self.scripts.append(a['src'])

class FrontendTests(unittest.TestCase):
    def test_unique_ids_and_local_assets(self):
        for path in (ROOT/'templates').glob('*.html'):
            page=Page(path)
            with self.subTest(page=path.name):
                self.assertEqual(len(page.ids),len(set(page.ids)))
                for script in page.scripts:
                    self.assertNotRegex(script,r'^(https?:)?//')
                    m=re.search(r"filename='([^']+)'",script)
                    if m:self.assertTrue((ROOT/'static'/m.group(1)).is_file(),m.group(1))
    def test_configuration_forms_preserved(self):
        page=Page(ROOT/'templates/configuration.html')
        for id in ('device-form','printer-form','association-form','alarms-form','detection-form','telegram-credentials-form',
                   'security-device','remove-device-select','remove-printer-select','association-monitor','alarms-monitor','detection-monitor','configuration-lifecycle'):
            self.assertIn(id,page.ids)
        self.assertEqual(set(page.sections),{'devices','printers','detection','notifications'})
    def test_device_first_labels_and_generation(self):
        config=(ROOT/'static/js/configuration.js').read_text();dash=(ROOT/'static/js/dashboard.js').read_text()
        self.assertIn('deviceLabel',config);self.assertIn('labels: deviceLabels',config)
        self.assertIn('state.generation',dash);self.assertIn('X-ROS-Generation',dash)
        self.assertIn('deviceId || "Unknown device"',dash)
    def test_common_navigation(self):
        nav=(ROOT/'static/js/admin_navigation.js').read_text()
        for label in ('Dashboard','Devices','Printers','Detection','Notifications','System','Account'):
            self.assertIn(label,nav)
        for name in ('dashboard.html','configuration.html','account.html','system.html','provisioning.html','wizard.html'):
            self.assertIn('js/admin_navigation.js',(ROOT/'templates'/name).read_text())

if __name__=='__main__':unittest.main(verbosity=2)
