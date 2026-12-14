# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Schema-v2 regression tests for editing saved printer definitions; no ROS or hardware."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from config_manager import ConfigManager, PrinterConfigurationConflict
from configuration_lifecycle import compare_configurations


class PrinterConfigurationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'config.yaml'
        self.manager = ConfigManager(self.path)
        self.manager.save({'schema_version': 2, 'server': {'receiver': {'host': '127.0.0.1', 'port': 8080}}, 'devices': {}, 'monitors': {}, 'printers': {}})
        self.manager.register_device('camera-01')
        self.manager.register_device('camera-02')
        self.original = {'backend': 'marlin', 'connection': {'serial_port': '/dev/ttyUSB0', 'baud_rate': 250000}}
        self.manager.register_printer('printer01', self.original)
        self.manager.register_printer('printer02', {'backend': 'mock'})
        self.monitor = self.manager.load()['devices']['camera-01']['monitor_id']
        self.manager.associate_printer(self.monitor, 'printer01')
        self.before = self.manager.load()

    def test_edit_preserves_other_configuration_and_applied_snapshot(self):
        changed = deepcopy(self.original); changed['connection']['baud_rate'] = 115200
        self.assertTrue(self.manager.update_printer('printer01', changed, expected=self.original))
        after = self.manager.load(); expected = deepcopy(self.before); expected['printers']['printer01'] = changed
        self.assertEqual(after, expected)
        self.assertEqual(compare_configurations(after, self.before)['changed_sections'], ['printers'])
        self.assertEqual(self.before['printers']['printer01'], self.original)

    def test_backend_transitions_preserve_association(self):
        old = self.original
        for new in ({'backend':'none'}, {'backend':'mock'}, {'backend':'marlin','connection':{'serial_port':'/dev/serial/by-path/test','baud_rate':57600}}):
            self.assertTrue(self.manager.update_printer('printer01', new, expected=old))
            self.assertEqual(self.manager.load()['monitors'][self.monitor]['printer_id'], 'printer01')
            self.assertEqual(self.manager.load()['printers']['printer01'], new)
            old = new

    def test_unassociated_printer(self):
        self.assertTrue(self.manager.update_printer('printer02', {'backend':'none'}, expected={'backend':'mock'}))
        self.assertEqual(self.manager.load()['monitors'], self.before['monitors'])

    def test_noop_does_not_save(self):
        with patch.object(self.manager, 'save') as save:
            self.assertFalse(self.manager.update_printer('printer01', self.original, expected=self.original))
            save.assert_not_called()

    def test_stale_edit_rejected(self):
        self.manager.update_printer('printer01', {'backend':'none'}, expected=self.original)
        before = self.path.read_bytes()
        with self.assertRaises(PrinterConfigurationConflict):
            self.manager.update_printer('printer01', {'backend':'mock'}, expected=self.original)
        self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_definitions_do_not_write(self):
        for invalid in (None, {}, {'backend':'unknown'}, {'backend':'mock','connection':{}}, {'backend':'marlin'}, {'backend':'marlin','connection':{'serial_port':' ', 'baud_rate':250000}}, {'backend':'marlin','connection':{'serial_port':'x', 'baud_rate':True}}, {'backend':'marlin','connection':{'serial_port':'x','baud_rate':0}}, {'backend':'none','printer_id':'new'}):
            with self.subTest(invalid=invalid):
                before = self.path.read_bytes()
                with self.assertRaises((ValueError,TypeError)):
                    self.manager.update_printer('printer01', invalid, expected=self.original)
                self.assertEqual(self.path.read_bytes(), before)
        with self.assertRaises((ValueError,TypeError)):
            self.manager.update_printer('printer01', {'backend':'none'}, expected={})

    def test_missing_printer_does_not_create(self):
        with self.assertRaises(KeyError):
            self.manager.update_printer('missing', {'backend':'none'}, expected={'backend':'mock'})
        self.assertEqual(self.manager.load(), self.before)

    def test_replace_failure_preserves_disk_and_memory(self):
        before = self.path.read_bytes()
        with patch('config_manager.os.replace', side_effect=OSError('simulated')):
            with self.assertRaises(OSError):
                self.manager.update_printer('printer01', {'backend':'none'}, expected=self.original)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self.manager.get_config(), self.before)
        self.assertFalse(list(self.path.parent.glob('*.tmp')))

if __name__ == '__main__': unittest.main(verbosity=2)
