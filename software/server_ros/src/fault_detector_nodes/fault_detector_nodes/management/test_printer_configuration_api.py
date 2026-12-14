# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Run in production server venv. Real Flask test client, only temporary files."""
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from unittest.mock import patch, Mock
import os
import unittest
from web_ui_manager import UIManager

class PrinterConfigurationAPITests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup);root=Path(temp.name)
        env=patch.dict(os.environ, {'FAULT_DETECTOR_ADMIN_FILE':str(root/'admin.json'), 'FAULT_DETECTOR_ADMIN_PASSWORD_HASH':'', 'FAULT_DETECTOR_WEB_SECRET_KEY':'', 'FAULT_DETECTOR_CONFIG_FILE':str(root/'config.yaml'), 'FAULT_DETECTOR_SECRETS_FILE':str(root/'secrets.yaml'), 'FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE':str(root/'device_credentials.json')});env.start();self.addCleanup(env.stop)
        self.ui=UIManager();self.ui.app.testing=True
        manager=self.ui.config_manager
        manager.save({'schema_version':2,'server':{'receiver':{'host':'127.0.0.1','port':8080}},'devices':{},'monitors':{},'printers':{}})
        manager.register_device('camera01');manager.register_printer('printer01',{'backend':'mock'});manager.associate_printer(manager.load()['devices']['camera01']['monitor_id'],'printer01')
        self.before=manager.load();self.ui.runtime_config=deepcopy(self.before)
        self.ui.system_manager.request=Mock(side_effect=AssertionError('Must never request lifecycle changes'))
        self.client=self.ui.app.test_client();self.path='/api/v1/printers/printer01';self.body={'expected':{'backend':'mock'},'printer':{'backend':'none'}}
        password='printer-config-test-only';setup=self.client.post('/setup',json={'setup_token':self.ui.admin_security.local_setup_token(),'password_enabled':True,'password':password,'confirmation':password},headers=self.csrf())
        self.assertEqual(setup.status_code,201,setup.json)
        # Anonymous client after setup; login is performed in the individual test.
        self.client=self.ui.app.test_client();self.password=password
    def csrf(self):return {'X-CSRF-Token':self.client.get('/csrf-token').json['csrf_token']}
    def login(self):self.assertEqual(self.client.post('/login',json={'password':self.password},headers=self.csrf()).status_code,200)
    def send(self,body=None,path=None):return self.client.patch(path or self.path,json=self.body if body is None else body,headers=self.csrf())
    def test_auth_csrf(self):
        self.assertEqual(self.send().status_code,401);self.login();self.assertEqual(self.client.patch(self.path,json=self.body).status_code,403);self.assertEqual(self.ui.config_manager.load(),self.before)
    def test_saved_only_noop_and_conflict(self):
        self.login();r=self.send();self.assertEqual(r.status_code,200,r.json);self.assertEqual(r.json,{'status':'updated','printer_id':'printer01','restart_required':True});self.assertEqual(self.ui.runtime_config,self.before);self.ui.system_manager.request.assert_not_called()
        self.assertEqual(self.ui.config_manager.load()['monitors'],self.before['monitors']);self.assertEqual(self.send().status_code,409)
        r=self.send({'expected':{'backend':'none'},'printer':{'backend':'none'}});self.assertEqual(r.json['restart_required'],False);self.assertEqual(r.json['status'],'unchanged')
    def test_invalid_and_missing(self):
        self.login();self.assertEqual(self.send({'printer':{'backend':'none'}}).status_code,400);self.assertEqual(self.send({'expected':{'backend':'mock'},'printer':{'backend':'marlin'}}).status_code,400);self.assertEqual(self.send(path='/api/v1/printers/missing').status_code,404);self.assertEqual(self.ui.config_manager.load(),self.before)
    def test_io_error(self):
        self.login()
        with patch.object(self.ui.config_manager,'save',side_effect=OSError('private diagnostic')):
            r=self.send();self.assertEqual(r.status_code,503);self.assertNotIn('private diagnostic',r.get_data(as_text=True))
        self.assertEqual(self.ui.config_manager.load(),self.before)
if __name__=='__main__':unittest.main(verbosity=2)
