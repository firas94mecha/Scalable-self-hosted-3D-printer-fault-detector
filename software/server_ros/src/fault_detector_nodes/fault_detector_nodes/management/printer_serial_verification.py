# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Optional, bounded M115 identification. Never used by discovery or registration."""
import os
import re
import stat
import time
from pathlib import Path
from serial_provisioner import ProvisioningError


def resolve_verification_port(inventory, path, device, owner):
    """Reject stale selections and another printer's saved/applied reservation."""
    for row in inventory['ports']:
        if path not in row['aliases'] or row['device'] != device:
            continue
        if (set(row['saved_by']) | set(row['applied_by'])) - {owner}:
            raise ProvisioningError('Adapter is reserved by another printer.')
        if str(Path(path).resolve()) != device:
            break
        return device
    raise ProvisioningError('Adapter changed or is no longer listed. Refresh USB ports and confirm the physical cable again.')


def parse_firmware_line(line):
    # Only expose bounded, printable firmware/machine fields, never serial logs.
    match = re.search(r'(?:^|\s)FIRMWARE_NAME:\s*(Marlin\b.*?)(?=\s+[A-Z][A-Z_0-9]+:|$)', line, re.I)
    if not match:
        return None
    machine = re.search(r'(?:^|\s)MACHINE_TYPE:\s*(.*?)(?=\s+[A-Z][A-Z_0-9]+:|$)', line)
    def clean(value):
        return ''.join(c for c in value if c.isprintable())[:160].strip()
    return {'firmware': clean(match.group(1)), 'machine_type': clean(machine.group(1)) if machine else None}


def verify_marlin(path, device, baud_rate):
    """Open only the explicitly selected USB serial adapter; send exactly M115.

    Call under the lifecycle/configuration locks with the backend stopped.
    Opening serial may reset some boards even with DTR/RTS deasserted.
    """
    import serial
    connection = None
    try:
        if str(Path(path).resolve()) != device:
            raise ProvisioningError('Adapter changed. Refresh USB ports.')
        before = os.stat(device)
        if not stat.S_ISCHR(before.st_mode):
            raise ProvisioningError('Selected adapter is not a serial character device.')
        connection = serial.Serial(port=None, baudrate=baud_rate, timeout=0.25,
                                   write_timeout=2, exclusive=True)
        connection.dtr = False
        connection.rts = False
        connection.port = device
        connection.open()
        opened = os.fstat(connection.fileno())
        if not stat.S_ISCHR(opened.st_mode) or opened.st_rdev != before.st_rdev or str(Path(path).resolve()) != device:
            raise ProvisioningError('Adapter changed during opening. No firmware query sent.')
        time.sleep(5)
        if str(Path(path).resolve()) != device:
            raise ProvisioningError('Adapter changed. No firmware query sent.')
        connection.reset_input_buffer()
        if connection.write(b'M115\n') != 5:
            raise ProvisioningError('Firmware query could not be sent completely.')
        deadline = time.monotonic() + 8
        pending = bytearray()
        total = 0
        while time.monotonic() < deadline:
            chunk = connection.read_until(b'\n', size=1024)
            if not chunk:
                continue
            total += len(chunk)
            pending.extend(chunk)
            if total > 16384 or len(pending) > 4096:
                raise ProvisioningError('Unexpected firmware response volume.')
            while b'\n' in pending:
                raw, _, rest = pending.partition(b'\n')
                pending = bytearray(rest)
                result = parse_firmware_line(raw.decode('utf-8', errors='replace').strip())
                if result:
                    return result
        raise ProvisioningError('No Marlin firmware response. Check the selected adapter, printer power and baud rate.')
    except ProvisioningError:
        raise
    except (OSError, ValueError, RuntimeError):
        raise ProvisioningError('Cannot verify Marlin connection. Check USB cable, baud rate, dialout permissions and other serial applications.') from None
    finally:
        if connection is not None:
            connection.close()
