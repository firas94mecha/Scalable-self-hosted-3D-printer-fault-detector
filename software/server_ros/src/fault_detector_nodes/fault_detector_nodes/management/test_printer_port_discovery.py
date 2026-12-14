# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Read-only inventory tests; no PySerial, hardware or ROS needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from printer_port_discovery import list_printer_ports


def config(**ports):
    return {'printers': {key: {'backend': 'marlin', 'connection': {'serial_port': str(value)}} for key, value in ports.items()}}


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.dev = Path(tmp.name)
        self.a, self.b = self.dev/'ttyUSB0', self.dev/'ttyUSB1'
        self.a.touch(); self.b.touch()
        for name in ('by-id', 'by-path'):
            (self.dev/'serial'/name).mkdir(parents=True)
        self.path_a = self.dev/'serial/by-path/socket-a'; self.path_a.symlink_to(self.a)
        self.path_b = self.dev/'serial/by-path/socket-b'; self.path_b.symlink_to(self.b)
        self.shared_id = self.dev/'serial/by-id/identical-CH340'; self.shared_id.symlink_to(self.b)
        self.detected = [{'port': str(self.a), 'description': 'CH340'}, {'port': str(self.shared_id), 'description': 'CH340'}]

    def inventory(self, saved=None, applied=None):
        return list_printer_ports(saved, applied, discover=lambda:self.detected, dev=self.dev)

    def test_prefers_physical_paths_and_retains_aliases(self):
        result = self.inventory()
        a,b = result['ports']
        self.assertEqual(a['port'], str(self.path_a))
        self.assertEqual(b['port'], str(self.path_b))
        self.assertNotIn(str(self.shared_id), a['aliases'])
        self.assertIn(str(self.shared_id), b['aliases'])

    def test_saved_and_applied_reservations_follow_aliases(self):
        result = self.inventory(config(saved=self.shared_id), config(running=self.path_b))
        self.assertTrue(result['applied_snapshot_available'])
        self.assertEqual(result['ports'][1]['saved_by'], ['saved'])
        self.assertEqual(result['ports'][1]['applied_by'], ['running'])
        self.assertEqual(result['ports'][0]['saved_by'], [])

    def test_deduplicates_and_excludes_broken_aliases(self):
        (self.dev/'serial/by-id/broken').symlink_to(self.dev/'missing')
        self.detected.append({'port':str(self.path_a),'description':'duplicate'})
        result=self.inventory()
        self.assertEqual(len(result['ports']),2)
        self.assertNotIn(str(self.dev/'serial/by-id/broken'),result['ports'][0]['aliases'])

    def test_no_ports_and_unknown_applied(self):
        self.detected=[]
        self.assertEqual(self.inventory(),{'ports':[],'applied_snapshot_available':False})

    def test_raw_port_fallback(self):
        self.path_a.unlink()
        self.assertEqual(next(p for p in self.inventory()['ports'] if p['device']==str(self.a))['port'],str(self.a))

if __name__ == '__main__': unittest.main(verbosity=2)
