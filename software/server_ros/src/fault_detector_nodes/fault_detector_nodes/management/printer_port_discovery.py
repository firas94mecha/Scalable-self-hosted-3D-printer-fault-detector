# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Read-only serial inventory for printer forms. Never opens a serial port."""
from pathlib import Path
from serial_provisioner import discover_ports


def list_printer_ports(saved, applied, *, discover=discover_ports, dev=Path('/dev')):
    """One physical adapter per row, retaining stable aliases and reservations.

    Enumeration is advisory: USB paths and reservations may change afterwards.
    Prefer by-path to avoid ambiguous CH340 by-id aliases.
    """
    def canonical(path):
        return str(Path(path).resolve())

    aliases = {}
    for directory in ('by-path', 'by-id'):
        for path in sorted((dev / 'serial' / directory).glob('*')):
            if path.is_symlink() and path.exists():
                aliases.setdefault(canonical(path), []).append(str(path))

    def reservations(config):
        result = {}
        for identifier, printer in (config or {}).get('printers', {}).items():
            if printer['backend'] == 'marlin':
                path = printer['connection']['serial_port']
                result.setdefault(canonical(path), set()).add(identifier)
        return result

    saved_reservations, applied_reservations = reservations(saved), reservations(applied)
    ports = {}
    for detected in discover():
        physical = canonical(detected['port'])
        if physical in ports:
            continue
        paths = set(aliases.get(physical, []))
        paths.add(detected['port'])
        paths.add(physical)
        paths = sorted(paths, key=lambda p: (0 if '/by-path/' in p else 1 if '/by-id/' in p else 2, p))
        ports[physical] = {
            'port': paths[0], 'aliases': paths, 'device': physical,
            'description': detected['description'],
            'saved_by': sorted(saved_reservations.get(physical, ())),
            'applied_by': sorted(applied_reservations.get(physical, ())),
        }
    return {'ports': sorted(ports.values(), key=lambda p: p['port']),
            'applied_snapshot_available': applied is not None}
