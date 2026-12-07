# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""ESP32 serial protocol adapter for the existing 115200-baud firmware.

Never returns raw serial logs, transmitted commands, Wi-Fi passwords or tokens.
"""
import ipaddress
import re
import time
from pathlib import Path


class ProvisioningError(RuntimeError):
    pass


HELP_COMMANDS = {'PING','HELP','STATUS','SET SSID <ssid>','SET PASSWORD <password>',
                 'CLEAR PASSWORD','SET SERVER <host> <port>','SET DEVICE <device_id>',
                 'SET TOKEN <token>','SAVE','RESET CONFIRM'}
DEVICE_ID = re.compile(r'[A-Za-z0-9_-]{1,64}')
TOKEN = re.compile(r'[A-Za-z0-9_-]{43}')


def text_value(value, name, maximum, minimum=1):
    if not isinstance(value,str): raise ValueError(f'Invalid {name}')
    try: size=len(value.encode('utf-8'))
    except UnicodeError: raise ValueError(f'Invalid {name} encoding') from None
    if not minimum<=size<=maximum or any(ord(c)<32 or ord(c)==127 for c in value) or value!=value.rstrip():
        raise ValueError(f'Invalid {name} length, control characters or trailing whitespace')
    return value


def validate_settings(data):
    ssid=text_value(data.get('wifi_ssid'),'Wi-Fi SSID',32)
    password=text_value(data.get('wifi_password'),'Wi-Fi password',63,0)
    if password and len(password.encode('utf-8'))<8:
        raise ValueError('Wi-Fi password must contain 8–63 bytes, or explicitly select an open network')
    if type(data.get('open_network')) is not bool or data['open_network'] != (password==''):
        raise ValueError('Confirm an open Wi-Fi network when using an empty password')
    host=text_value(data.get('server_host'),'server host',253)
    # The ESP32 firmware supports a host name or IPv4, not URLs, IPv6 or wildcard/loopback addresses.
    try:
        address=ipaddress.IPv4Address(host)
    except ipaddress.AddressValueError:
        if host.lower()=='localhost' or host.lower().endswith('.localhost') or re.fullmatch(r'[0-9.]+',host):
            raise ValueError('Enter the server LAN IPv4 address or DNS hostname, not localhost')
        if not all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',x) for x in host.split('.')):
            raise ValueError('Invalid server hostname')
    else:
        if address.is_loopback or address.is_unspecified or address.is_multicast or address.is_reserved:
            raise ValueError('Enter the server LAN IPv4 address, not a loopback/wildcard address')
    port=data.get('server_port')
    if type(port) is not int or not 1<=port<=65535: raise ValueError('Invalid server port (1–65535)')
    return {'wifi_ssid':ssid,'wifi_password':password,'server_host':host,'server_port':port}


def discover_ports():
    from serial.tools.list_ports import comports
    ports={}
    for item in comports(include_links=True):
        path=Path(item.device)
        canonical=str(path.resolve())
        if not re.fullmatch(r'/dev/tty(?:USB|ACM)\d+',canonical): continue
        if item.vid is None and 'USB' not in item.hwid.upper(): continue
        # Prefer the stable symlink when PySerial reports one.
        if canonical not in ports or '/by-id/' in item.device:
            ports[canonical]={'port':item.device,'description':str(item.description or 'USB serial adapter')[:160]}
    return sorted(ports.values(),key=lambda x:x['port'])


def protected_ports(*configs):
    return {str(Path(p['connection']['serial_port']).resolve())
            for config in configs if config for p in config['printers'].values() if p['backend']=='marlin'}


def select_port(requested, excluded):
    if not isinstance(requested,str) or len(requested)>512: raise ProvisioningError('Select a listed USB serial adapter')
    allowed={p['port'] for p in discover_ports()}
    if requested not in allowed: raise ProvisioningError('Serial adapter is no longer available; refresh the list')
    canonical=str(Path(requested).resolve())
    if canonical in excluded: raise ProvisioningError('This port is reserved by a printer configuration')
    if not Path(canonical).is_char_device(): raise ProvisioningError('Serial device disconnected')
    return canonical


class ESP32Provisioner:
    TIMEOUT=45.0
    def __init__(self,port,transport=None):
        self.port=port;self.serial=transport;self._external=transport is not None;self._buffer=bytearray()
    def __enter__(self):
        if self._external:
            return self

        import serial

        try:
            self.serial = serial.Serial(
                port=None,
                baudrate=115200,
                timeout=0.25,
                write_timeout=3,
                exclusive=True
            )

            self.serial.dtr = False
            self.serial.rts = False

            self.serial.port = self.port
            self.serial.open()

            # Allow the ESP32 to stabilize after opening the serial port.
            time.sleep(5)

            self.serial.reset_input_buffer()
            self._buffer.clear()

        except (OSError, serial.SerialException):
            if self.serial is not None:
                self.serial.close()

            raise ProvisioningError(
                "Cannot open serial adapter. Check dialout permissions, "
                "cable and other serial programs."
            ) from None

        return self
    def __exit__(self,*args):
        if not self._external and self.serial is not None: self.serial.close()

    def _exchange(self,command,label,done):
        # Only callers with validated fields can construct these fixed commands.
        # Do not put the command text into an exception or log.
        try:
            payload=(command+'\n').encode('utf-8')
            if self.serial.write(payload)!=len(payload): raise ProvisioningError(f'{label}: incomplete serial write')
            deadline=time.monotonic()+self.TIMEOUT
            lines=[]
            while time.monotonic()<deadline:
                chunk=self.serial.read_until(b'\n',size=1024)
                if not chunk: continue
                self._buffer.extend(chunk)
                if len(self._buffer)>4096:
                    self._buffer.clear();raise ProvisioningError(f'{label}: unexpected serial response')
                while b'\n' in self._buffer:
                    raw,_,tail=self._buffer.partition(b'\n');self._buffer=bytearray(tail)
                    line=raw.rstrip(b'\r').decode('utf-8',errors='replace')
                    if line.startswith('ERROR:') or line=='Unknown command. Type HELP.':
                        raise ProvisioningError(f'{label}: firmware rejected the command')
                    lines.append(line)
                    # Keep only bounded responses; never return arbitrary serial logs to the browser.
                    if len(lines)>512: raise ProvisioningError(f'{label}: unexpected serial response volume')
                    if done(line,lines): return lines
            raise ProvisioningError(f'{label}: no expected firmware response. Check power, baud rate and Wi-Fi reconnect delays.')
        except ProvisioningError: raise
        except (OSError,ValueError,RuntimeError): raise ProvisioningError(f'{label}: serial communication failed or disconnected') from None

    def _expect(self,command,label,response):
        self._exchange(command,label,lambda line,lines:line==response)

    def identify(self):
        self._expect('PING','Identify device','PONG')
        lines=self._exchange('HELP','Check firmware protocol',lambda line,lines:line=='RESET CONFIRM')
        if not HELP_COMMANDS.issubset(lines): raise ProvisioningError('Unsupported firmware provisioning protocol')
        return self.status()

    def status(self):
        lines=self._exchange('STATUS','Read device status',lambda line,lines:line=='----------------------------')
        try:
            start=lines.index('--- Configuration Status ---')
            entries=dict(line.split(': ',1) for line in lines[start+1:] if ': ' in line)
            device=entries['Device ID'];ssid=entries['WiFi SSID'];server=entries['Server']
            host,port=server.rsplit(':',1)
            if device and not DEVICE_ID.fullmatch(device): raise ValueError
            if len(ssid.encode('utf-8'))>32 or len(host)>253 or not port.isascii() or not port.isdigit() or not 0<=int(port)<=65535:raise ValueError
            if entries['NVS configuration'] not in ('VALID','NOT AVAILABLE (missing or invalid)'):raise ValueError
            if entries['Pending configuration'] not in ('VALID','INCOMPLETE'):raise ValueError
            if entries['WiFi password'] not in ('SET','NOT SET') or entries['Authentication token'] not in ('SET','NOT SET'):raise ValueError
            return {'device_id':device,'wifi_ssid':ssid,'server_host':host,'server_port':int(port),
                    'nvs_valid':entries['NVS configuration']=='VALID','pending_valid':entries['Pending configuration']=='VALID',
                    'password_set':entries['WiFi password']=='SET','token_set':entries['Authentication token']=='SET'}
        except (KeyError,ValueError,UnicodeError): raise ProvisioningError('Firmware returned an incomplete or unsupported STATUS response') from None

    def save(self,settings,device_id,token):
        if not isinstance(device_id,str) or not DEVICE_ID.fullmatch(device_id) or not isinstance(token,str) or not TOKEN.fullmatch(token):
            raise ProvisioningError('Invalid device identity or token')
        # Validate again here so direct use is safe too.
        data=validate_settings(dict(settings,open_network=settings.get('wifi_password')==''))
        self._expect('SET SSID '+data['wifi_ssid'],'Set Wi-Fi SSID','WiFi SSID updated in memory.')
        if data['wifi_password']:
            self._expect('SET PASSWORD '+data['wifi_password'],'Set Wi-Fi password','WiFi password updated in memory.')
        else:
            self._expect('CLEAR PASSWORD','Set open Wi-Fi network','WiFi password cleared in memory.')
        self._expect(f"SET SERVER {data['server_host']} {data['server_port']}",'Set server','Server settings updated in memory.')
        self._expect('SET DEVICE '+device_id,'Set device identity','Device ID updated in memory.')
        self._expect('SET TOKEN '+token,'Set authentication token','Authentication token updated in memory.')
        status=self.status()
        if not (status['pending_valid'] and status['device_id']==device_id and status['wifi_ssid']==data['wifi_ssid']
                and status['server_host']==data['server_host'] and status['server_port']==data['server_port']
                and status['password_set']==bool(data['wifi_password']) and status['token_set']):
            raise ProvisioningError('Pending device settings do not match; NVS SAVE was not sent. Restart before retrying.')
        try:
            self._expect('SAVE','Save to NVS','Configuration saved successfully.')
        except ProvisioningError:
            raise ProvisioningError('NVS SAVE was not confirmed. Server token was not changed. Power-cycle the device and provision again.') from None
