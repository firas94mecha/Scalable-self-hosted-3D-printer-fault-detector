# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Saved-vs-applied semantics using actual configuration managers and temporary files."""
import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from pathlib import Path
from threading import RLock,Lock
from config_manager import ConfigManager
from secrets_manager import SecretsManager
from configuration_lifecycle import compare_configurations,configuration_status

class ConfigurationLifecycleTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup);root=Path(tmp.name)
        config=ConfigManager(str(root/'config.yaml'));config.save({'schema_version':2,'server':{'receiver':{'host':'127.0.0.1','port':8080}},'devices':{},'monitors':{},'printers':{}})
        config.register_device('cam01')
        manager=SimpleNamespace(lock=RLock(),status=Mock(return_value={'state':'running','ready':True}),secret_snapshot=root/'applied-secrets.yaml')
        self.ui=SimpleNamespace(config_manager=config,secrets_manager=SecretsManager(str(root/'secrets.yaml')),system_manager=manager,config_lock=Lock(),secrets_lock=Lock(),runtime_config=config.load())
    def test_applied(self):
        self.assertEqual(configuration_status(self.ui)['state'],'applied')
    def test_new_device_and_revert(self):
        self.ui.config_manager.register_device('cam02');status=configuration_status(self.ui)
        self.assertTrue(status['pending']);self.assertEqual(status['pending_devices'],['cam02'])
        self.ui.config_manager.delete_device('cam02');self.assertFalse(configuration_status(self.ui)['pending'])
    def test_detection_update(self):
        self.ui.config_manager.update_monitor_detection('monitor01',{'filament':{'filament_motion_timeout_ms':25000}})
        self.assertEqual(configuration_status(self.ui)['changed_sections'],['monitors'])
    def test_stopped_and_starting(self):
        for state,expected in [('stopped','not_applied'),('starting','unverified'),('failed','unverified')]:
            self.ui.system_manager.status.return_value={'state':state,'ready':False}
            status=configuration_status(self.ui);self.assertEqual(status['state'],expected);self.assertIsNone(status['pending'])
    def test_invalid_saved(self):
        self.ui.config_manager.config_path.write_text('invalid: yaml')
        self.assertEqual(configuration_status(self.ui)['state'],'invalid')
    def test_telegram_credentials_only_when_used(self):
        data={'telegram':{'bot_token':'123:abc','chat_id':'123'}}
        self.ui.secrets_manager.save(data)
        self.assertFalse(configuration_status(self.ui)['pending'])
        self.ui.config_manager.update_monitor_alarms('monitor01',{'telegram':True})
        self.assertTrue(configuration_status(self.ui)['pending'])
        self.ui.runtime_config=self.ui.config_manager.load()
        SecretsManager(str(self.ui.system_manager.secret_snapshot)).save(data)
        self.assertFalse(configuration_status(self.ui)['pending'])
        self.ui.secrets_manager.save({'telegram':{'bot_token':'456:def','chat_id':'123'}})
        status=configuration_status(self.ui);self.assertTrue(status['pending']);self.assertEqual(status['changed_sections'],['telegram_credentials']);self.assertNotIn('456:def',str(status))
    def test_invalid_telegram(self):
        self.ui.config_manager.update_monitor_alarms('monitor01',{'telegram':True})
        self.assertEqual(configuration_status(self.ui)['state'],'invalid')

if __name__=='__main__':unittest.main(verbosity=2)
