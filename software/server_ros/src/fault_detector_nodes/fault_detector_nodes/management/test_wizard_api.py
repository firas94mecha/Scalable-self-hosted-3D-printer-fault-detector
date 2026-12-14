# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Wizard reuses the current schema and authenticated configuration endpoints."""
import unittest
from unittest.mock import Mock
import test_admin_flask as baseline

class WizardTests(unittest.TestCase):
    setUp=baseline.AdminFlaskTests.setUp
    make_ui=staticmethod(baseline.AdminFlaskTests.make_ui)
    csrf=staticmethod(baseline.AdminFlaskTests.csrf)
    post=baseline.AdminFlaskTests.post
    setup_data=baseline.AdminFlaskTests.setup_data
    configure=baseline.AdminFlaskTests.configure
    login=baseline.AdminFlaskTests.login
    def test_wizard_authentication(self):
        self.ui.app.jinja_loader.mapping['wizard.html']='wizard'
        self.assertEqual(self.client.get('/wizard').location,'/setup');self.configure('a')
        self.assertEqual(self.client.get('/wizard').location,'/login');self.login(self.client,'a')
        self.assertEqual(self.client.get('/wizard').status_code,200)
    def test_partial_setup_resumable(self):
        self.configure(None);result=self.post(self.client,'/api/v1/devices',{'device_id':'cam01'})
        self.assertEqual(result.status_code,201);mid=result.json['monitor_id']
        self.assertEqual(self.post(self.client,'/api/v1/printers',{'printer_id':'mock01','backend':'mock'}).status_code,201)
        url=f'/api/v1/monitors/{mid}/printer';self.assertEqual(self.client.patch(url,json={'printer_id':'mock01'},headers=self.csrf(self.client)).status_code,200)
        self.assertEqual(self.client.patch(f'/api/v1/monitors/{mid}/detection',json={'filament':{'filament_motion_timeout_ms':25000}},headers=self.csrf(self.client)).status_code,200)
        self.assertEqual(self.client.patch(f'/api/v1/monitors/{mid}/alarms',json={'pc':True},headers=self.csrf(self.client)).status_code,200)
        restarted=self.make_ui();config=restarted.app.test_client().get('/api/v1/config').json['config'];monitor=config['monitors'][config['devices']['cam01']['monitor_id']]
        self.assertEqual(monitor['printer_id'],'mock01');self.assertEqual(monitor['detection']['filament']['filament_motion_timeout_ms'],25000);self.assertTrue(monitor['alarms']['pc'])
        self.assertEqual(config['schema_version'],2)
    def test_monitor_only(self):
        self.configure(None);r=self.post(self.client,'/api/v1/devices',{'device_id':'cam02'});mid=r.json['monitor_id']
        self.assertIsNone(self.ui.config_manager.load()['monitors'][mid]['printer_id'])
        self.assertEqual(self.client.patch(f'/api/v1/monitors/{mid}/printer',json={'printer_id':None},headers=self.csrf(self.client)).status_code,200)

if __name__=='__main__':unittest.main(verbosity=2)
