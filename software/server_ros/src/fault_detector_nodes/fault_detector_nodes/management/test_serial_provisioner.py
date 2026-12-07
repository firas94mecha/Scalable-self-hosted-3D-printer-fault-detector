# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Run without ESP32 or PySerial; fake firmware has the exact current responses."""
import unittest
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory
from serial_provisioner import ESP32Provisioner,ProvisioningError,HELP_COMMANDS,validate_settings,protected_ports
from device_credential_manager import DeviceCredentialManager

TOKEN='x'*43
SETTINGS={'wifi_ssid':'Train test','wifi_password':'example123','server_host':'10.42.0.1','server_port':18080,'open_network':False}

class FakeFirmware:
    def __init__(self):
        self.lines=deque();self.commands=[];self.fail=None;self.ssid='';self.password='';self.host='';self.port=0;self.device='';self.token='';self.saved=False;self.bad_help=False
    def write(self,data):
        command=data.decode().rstrip('\n');self.commands.append(command)
        if self.fail and command.startswith(self.fail):
            self.reply('ERROR: rejected');return len(data)
        if command=='PING':self.reply('PONG')
        elif command=='HELP':self.reply(*sorted((HELP_COMMANDS-{'RESET CONFIRM','SET TOKEN <token>'}) if self.bad_help else HELP_COMMANDS-{'RESET CONFIRM'}),'RESET CONFIRM')
        elif command=='STATUS':
            self.reply('--- Configuration Status ---','NVS configuration: '+('VALID' if self.saved else 'NOT AVAILABLE (missing or invalid)'),
                'Pending configuration: '+('VALID' if all([self.ssid,self.host,self.port,self.device,self.token]) else 'INCOMPLETE'),
                'Device ID: '+self.device,'WiFi SSID: '+self.ssid,f'Server: {self.host}:{self.port}',
                'WiFi password: '+('SET' if self.password else 'NOT SET'),'Authentication token: '+('SET' if self.token else 'NOT SET'),'----------------------------')
        elif command.startswith('SET SSID '):self.ssid=command[9:];self.reply('WiFi SSID updated in memory.')
        elif command.startswith('SET PASSWORD '):self.password=command[13:];self.reply('WiFi password updated in memory.')
        elif command=='CLEAR PASSWORD':self.password='';self.reply('WiFi password cleared in memory.')
        elif command.startswith('SET SERVER '):self.host,port=command[11:].rsplit(' ',1);self.port=int(port);self.reply('Server settings updated in memory.')
        elif command.startswith('SET DEVICE '):self.device=command[11:];self.reply('Device ID updated in memory.')
        elif command.startswith('SET TOKEN '):self.token=command[10:];self.reply('Authentication token updated in memory.')
        elif command=='SAVE':self.saved=True;self.reply('Configuration saved successfully.','Restart ESP32-CAM to activate the new configuration.')
        else:self.reply('Unknown command. Type HELP.')
        return len(data)
    def reply(self,*lines):
        for line in lines:self.lines.append((line+'\r\n').encode())
    def read_until(self,expected,size):return self.lines.popleft() if self.lines else b''

class SerialTests(unittest.TestCase):
    def setUp(self):
        self.firmware=FakeFirmware();self.serial=ESP32Provisioner('/dev/fake',self.firmware);self.serial.TIMEOUT=.01
    def test_valid_and_invalid_settings(self):
        self.assertEqual(validate_settings(SETTINGS)['server_port'],18080)
        for changes in ({'wifi_ssid':'a\nSAVE'},{'wifi_ssid':'é'*17},{'wifi_password':'short'}, {'wifi_password':'password '},
                        {'wifi_password':''},{'server_host':'127.0.0.1'},{'server_host':'http://a'},{'server_port':True}):
            with self.subTest(changes=changes),self.assertRaises(ValueError):validate_settings(dict(SETTINGS,**changes))
    def test_identify_empty_and_save(self):
        self.assertFalse(self.serial.identify()['nvs_valid']);self.serial.save(SETTINGS,'cam01',TOKEN)
        self.assertTrue(self.firmware.saved);self.assertEqual(self.firmware.commands[-1],'SAVE')
        status=self.serial.status();self.assertTrue(status['token_set']);self.assertNotIn(TOKEN,str(status));self.assertNotIn('example123',str(status))
    def test_open_network(self):
        self.serial.save(dict(SETTINGS,wifi_password='',open_network=True),'cam01',TOKEN)
        self.assertIn('CLEAR PASSWORD',self.firmware.commands);self.assertEqual(self.firmware.password,'')
    def test_unsupported_help_never_writes_secrets(self):
        self.firmware.bad_help=True
        with self.assertRaises(ProvisioningError):self.serial.identify()
        self.assertEqual(self.firmware.commands,['PING','HELP'])
    def test_stage_failure_never_saves(self):
        self.firmware.fail='SET TOKEN'
        with self.assertRaises(ProvisioningError) as cm:self.serial.save(SETTINGS,'cam01',TOKEN)
        self.assertNotIn(TOKEN,str(cm.exception));self.assertNotIn('SAVE',self.firmware.commands)
    def test_unconfirmed_save(self):
        self.firmware.fail='SAVE'
        with self.assertRaisesRegex(ProvisioningError,'NVS SAVE was not confirmed'):self.serial.save(SETTINGS,'cam01',TOKEN)
    def test_timeout(self):
        self.firmware.reply=lambda *x:None
        with self.assertRaisesRegex(ProvisioningError,'no expected firmware response'):self.serial.identify()
    def test_protected_port_alias(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);path=root/'printer';path.touch();alias=root/'alias';alias.symlink_to(path)
            config={'printers':{'p':{'backend':'marlin','connection':{'serial_port':str(alias)}}}}
            self.assertEqual(protected_ports(config),{str(path)})
    def test_credential_transaction(self):
        with TemporaryDirectory() as tmp:
            manager=DeviceCredentialManager(str(Path(tmp)/'credentials.json'));old=manager.issue_token('cam01')
            def fail(token):raise ProvisioningError('no save')
            with self.assertRaises(ProvisioningError):manager.provision_token('cam01',fail,rotate=True)
            self.assertTrue(manager.authenticate('cam01',old))
            new=[];manager.provision_token('cam01',new.append,rotate=True)
            self.assertFalse(manager.authenticate('cam01',old));self.assertTrue(manager.authenticate('cam01',new[0]))
            self.assertNotIn(new[0],manager.path.read_text());self.assertIsNotNone(manager.credential_marker('cam01'))
            manager.revoke_token('cam01');self.assertIsNone(manager.credential_marker('cam01'))
    def test_no_implicit_rotation(self):
        with TemporaryDirectory() as tmp:
            manager=DeviceCredentialManager(str(Path(tmp)/'credentials.json'));old=manager.issue_token('cam01');sent=[]
            with self.assertRaises(ValueError):manager.provision_token('cam01',sent.append,rotate=False)
            self.assertEqual(sent,[]);self.assertTrue(manager.authenticate('cam01',old))

if __name__=='__main__':unittest.main(verbosity=2)
