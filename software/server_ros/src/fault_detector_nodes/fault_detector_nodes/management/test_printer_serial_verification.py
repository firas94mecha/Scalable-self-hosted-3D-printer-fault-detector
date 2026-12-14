# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Unit tests of fixed-command verification; no hardware or real serial opens."""
import stat
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch
from printer_serial_verification import parse_firmware_line, resolve_verification_port, verify_marlin
from serial_provisioner import ProvisioningError


class SerialVerificationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'by-path'; self.path.symlink_to('/dev/null')
        self.device = '/dev/null'
        self.inventory = {'ports':[{'aliases':[str(self.path), self.device], 'device':self.device, 'saved_by':['printer01'], 'applied_by':[]}]}
        self.connection = Mock()
        self.connection.write.return_value = 5
        self.connection.fileno.return_value = 123
        self.connection.read_until.side_effect = [b'echo:boot\n', b'FIRMWARE_NAME:Mar', b'lin 2.1.2 SOURCE_CODE_URL:https://example.invalid MACHINE_TYPE:Ender-3 EXTRUDER_COUNT:1\n']
        self.serial = Mock(return_value=self.connection)
        module = SimpleNamespace(Serial=self.serial)
        for p in (patch.dict(sys.modules, {'serial':module}), patch('printer_serial_verification.os.fstat', return_value=SimpleNamespace(st_mode=stat.S_IFCHR, st_rdev=Path(self.device).stat().st_rdev)), patch('printer_serial_verification.time.sleep')):
            p.start(); self.addCleanup(p.stop)

    def verify(self):
        return verify_marlin(str(self.path), self.device, 250000)

    def test_only_m115_and_exclusive_serial_open(self):
        result = self.verify()
        self.assertEqual(result, {'firmware':'Marlin 2.1.2','machine_type':'Ender-3'})
        self.serial.assert_called_once_with(port=None, baudrate=250000, timeout=0.25, write_timeout=2, exclusive=True)
        self.assertFalse(self.connection.dtr); self.assertFalse(self.connection.rts)
        self.assertEqual(self.connection.port,self.device)
        self.connection.write.assert_called_once_with(b'M115\n')
        self.connection.close.assert_called_once()

    def test_reservations_and_changed_alias(self):
        self.assertEqual(resolve_verification_port(self.inventory,str(self.path),self.device,'printer01'),self.device)
        for owner in (None,'printer02'):
            with self.assertRaises(ProvisioningError):resolve_verification_port(self.inventory,str(self.path),self.device,owner)
        self.inventory['ports'][0]['applied_by']=['other']
        with self.assertRaises(ProvisioningError):resolve_verification_port(self.inventory,str(self.path),self.device,'printer01')
        self.inventory['ports'][0]['applied_by']=[]
        self.path.unlink();self.path.symlink_to('/dev/zero')
        with self.assertRaises(ProvisioningError):resolve_verification_port(self.inventory,str(self.path),self.device,'printer01')
        self.serial.assert_not_called()

    def test_non_marlin_and_bounded_fields(self):
        for line in ('ok','FIRMWARE_NAME:Klipper','PONG','FIRMWARE_NAME:NotMarlin'):
            self.assertIsNone(parse_firmware_line(line))
        self.assertEqual(len(parse_firmware_line('FIRMWARE_NAME:Marlin '+'x'*2000)['firmware']),160)
        self.assertEqual(parse_firmware_line('FIRMWARE_NAME:Marlin 2.0')['machine_type'],None)

    def test_unresponsive_serial_closes(self):
        self.connection.read_until.side_effect=None;self.connection.read_until.return_value=b''
        with patch('printer_serial_verification.time.monotonic',side_effect=[0,1,9]):
            with self.assertRaisesRegex(ProvisioningError,'No Marlin firmware'):self.verify()
        self.connection.close.assert_called_once()

    def test_incomplete_write_closes(self):
        self.connection.write.return_value=2
        with self.assertRaisesRegex(ProvisioningError,'completely'):self.verify()
        self.connection.close.assert_called_once()

    def test_wrong_device_during_open_sends_nothing(self):
        with patch('printer_serial_verification.os.fstat',return_value=SimpleNamespace(st_mode=stat.S_IFCHR,st_rdev=-1)):
            with self.assertRaisesRegex(ProvisioningError,'changed during opening'):self.verify()
        self.connection.write.assert_not_called();self.connection.close.assert_called_once()

    def test_excessive_response_closes(self):
        self.connection.read_until.side_effect=None;self.connection.read_until.return_value=b'x'*1024
        with self.assertRaisesRegex(ProvisioningError,'volume'):self.verify()
        self.connection.close.assert_called_once()

    def test_open_failure_closes(self):
        self.connection.open.side_effect=OSError('private diagnostic')
        with self.assertRaisesRegex(ProvisioningError,'Cannot verify Marlin'):self.verify()
        self.connection.write.assert_not_called();self.connection.close.assert_called_once()

if __name__=='__main__':unittest.main(verbosity=2)
