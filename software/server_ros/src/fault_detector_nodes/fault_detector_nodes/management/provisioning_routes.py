# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Local authenticated USB provisioning; only fixed firmware commands are sent."""
from pathlib import Path
from contextlib import contextmanager
import fcntl
import os
import stat
import threading
import time
from flask import g,request,redirect,render_template
from ros_system_manager import private_directory
from printer_port_discovery import list_printer_ports
from printer_serial_verification import resolve_verification_port, verify_marlin
from serial_provisioner import (ESP32Provisioner,ProvisioningError,discover_ports,protected_ports,
                               select_port,validate_settings,DEVICE_ID)



@contextmanager
def provisioning_lifecycle_lock():
    """Share the lifecycle lock with ROSSystemManager, including other UI processes."""
    fd = None
    try:
        lock_dir = Path.home() / '.local/state/fault-detector'
        private_directory(lock_dir)
        fd = os.open(lock_dir / 'ros-lifecycle.lock',
                     os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
            raise PermissionError('Invalid lifecycle lock')
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (OSError, PermissionError):
        if fd is not None:
            os.close(fd)
        raise ProvisioningError('Cannot acquire ROS lifecycle lock. Wait for other operations to finish.') from None
    try:
        yield
    finally:
        os.close(fd)


def printer_reservations(*configs):
    """Canonical USB path -> all printer IDs reserving that path."""
    reservations = {}
    for config in configs:
        if not config:
            continue
        for printer_id, printer in config['printers'].items():
            if printer['backend'] == 'marlin':
                path = str(Path(printer['connection']['serial_port']).resolve())
                reservations.setdefault(path, set()).add(printer_id)
    return reservations


def stopped_for_override(manager, status):
    # Failed/unavailable/starting states must never permit a reservation override.
    return (status.get('state') == 'stopped' and status.get('unit_active') is False
            and status.get('active_sessions') == [] and manager.safe_stopped())

def register_provisioning_routes(ui,require_login,require_csrf):
    app=ui.app;manager=ui.system_manager
    verify_lock=threading.Lock()
    def safe_to_provision():
        status=manager.status(sessions=True)
        if status['state'] not in ('stopped','running','failed') or status['active_sessions']!=[]:
            raise ProvisioningError('End active monitoring sessions or stop the backend before provisioning. Unknown session state is not safe.')
        if status['state']=='failed' and status.get('unit_active') is not False:
            raise ProvisioningError('Stop the failed ROS backend before provisioning')
        return status
    def config_and_port(data, status):
        config = ui.config_manager.load()
        if data.get('confirm_esp32') is not True:
            raise ValueError('Confirm this physical USB device is the ESP32-CAM, not a printer')
        # Validate against current enumeration first; no serial IO has occurred yet.
        port = select_port(data.get('port'), set())
        excluded = protected_ports(config, ui.runtime_config)
        if port in excluded:
            if not stopped_for_override(manager, status):
                raise ProvisioningError('USB adapter is reserved by a printer. Stop the ROS backend before proceeding.')
            if data.get('confirm_reserved_port') is not True:
                raise ProvisioningError('USB adapter is reserved by a printer. Disconnect the affected printer(s) and explicitly confirm this is the ESP32 adapter.')
        return config, port

    def body(fields, optional=()):
        if not request.is_json or request.content_length is None or request.content_length>8192:raise ValueError('Invalid request body')
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or not set(fields)<=set(data)<=set(fields)|set(optional):raise ValueError('Invalid request fields')
        if 'confirm_reserved_port' in data and type(data['confirm_reserved_port']) is not bool:
            raise ValueError('Invalid reservation confirmation flag')
        return data
    def error(exc,status):return {'error':str(exc)},status
    @app.get('/provisioning')
    def provisioning_page():
        if g.admin_setup_required:return redirect('/setup')
        if not g.admin_authenticated:return redirect('/login')
        return render_template('provisioning.html')
    @app.get('/api/v1/printer-ports')
    @require_login
    def printer_ports():
        # Read-only enumeration: do not probe, acquire a serial handle, or
        # require a stopped backend. Snapshot both configuration views.
        try:
            with manager.lock, ui.config_lock:
                saved = ui.config_manager.load()
                return list_printer_ports(saved, ui.runtime_config), 200, {'Cache-Control': 'no-store, private'}
        except Exception:
            return {'error': 'Cannot list printer serial ports. Refresh or enter a path manually.'}, 503

    @app.post('/api/v1/printer-ports/verify')
    @require_login
    @require_csrf
    def verify_printer_port():
        try:
            data = body({'port', 'device', 'printer_id', 'baud_rate', 'confirm_idle_printer'})
            path, device, owner, baud = (data[k] for k in ('port', 'device', 'printer_id', 'baud_rate'))
            if (not isinstance(path, str) or not path or len(path) > 512
                    or not isinstance(device, str) or not device or len(device) > 512
                    or (owner is not None and (not isinstance(owner, str) or not DEVICE_ID.fullmatch(owner)))
                    or type(baud) is not int or not 1 <= baud <= 4000000
                    or data['confirm_idle_printer'] is not True):
                raise ValueError('Select a detected adapter, enter a valid baud rate and explicitly confirm an idle printer.')
            with manager.lock, provisioning_lifecycle_lock():
                if not stopped_for_override(manager, manager.status(sessions=True)):
                    raise ProvisioningError('Stop the backend and verify shutdown before testing a printer connection.')
                with ui.config_lock:
                    saved = ui.config_manager.load()
                    if owner is not None and owner not in saved['printers']:
                        raise ProvisioningError('Printer definition changed. Reload the page.')
                    inventory = list_printer_ports(saved, ui.runtime_config)
                    canonical = resolve_verification_port(inventory, path, device, owner)
                    result = verify_marlin(path, canonical, baud)
            return {'verified': True, **result}, 200, {'Cache-Control': 'no-store, private'}
        except ValueError as exc:
            return error(exc, 400)
        except ProvisioningError as exc:
            return error(exc, 409)
        except Exception:
            return {'error': 'Marlin verification failed. Check the adapter, permissions and configuration.'}, 503

    @app.get('/api/v1/provisioning/ports')
    @require_login
    def provisioning_ports():
        try:
            with manager.lock,ui.config_lock:
                config=ui.config_manager.load()
                reservations = printer_reservations(config, ui.runtime_config)
                detected = discover_ports()
                override_allowed = False
                if any(str(Path(p['port']).resolve()) in reservations for p in detected):
                    override_allowed = stopped_for_override(manager, manager.status(sessions=True))
                ports = []
                for p in detected:
                    printers = sorted(reservations.get(str(Path(p['port']).resolve()), ()))
                    ports.append(dict(p, reserved_by=printers,
                                      selectable=not printers or override_allowed))
            addresses=[]
            try:
                import psutil,socket
                addresses=sorted({a.address for items in psutil.net_if_addrs().values() for a in items if a.family==socket.AF_INET and not a.address.startswith('127.')})
            except (ImportError,OSError):pass
            return {'ports':ports,'addresses':addresses,'receiver':config['server']['receiver']}
        except Exception:return {'error':'Cannot list USB serial adapters or load configuration'},503
    @app.post('/api/v1/provisioning/probe')
    @require_login
    @require_csrf
    def provisioning_probe():
        try:
            data=body({'port','confirm_esp32'}, optional={'confirm_reserved_port'})
            with manager.lock, provisioning_lifecycle_lock():
                status = safe_to_provision()
                with ui.config_lock:
                    config,port=config_and_port(data, status)
                    with ESP32Provisioner(port) as serial:
                        return {'status':'identified','device':serial.identify()}
        except ValueError as exc:return error(exc,400)
        except ProvisioningError as exc:return error(exc,409)
        except Exception:return {'error':'Serial probe failed. Check adapter and configuration.'},503
    @app.post('/api/v1/devices/<device_id>/provisioning')
    @require_login
    @require_csrf
    def provision_device(device_id):
        try:
            data=body({'port','confirm_esp32','wifi_ssid','wifi_password','open_network','server_host','server_port',
                       'expected_device_id','replace_identity','rotate_credential'}, optional={'confirm_reserved_port'})
            settings=validate_settings(data)
            if not DEVICE_ID.fullmatch(device_id):raise ValueError('Invalid device ID')
            if type(data['rotate_credential']) is not bool or type(data['replace_identity']) is not bool:raise ValueError('Invalid confirmation flags')
            if not isinstance(data['expected_device_id'],str) or (data['expected_device_id'] and not DEVICE_ID.fullmatch(data['expected_device_id'])):raise ValueError('Probe the physical ESP32 first')
            with manager.lock, provisioning_lifecycle_lock():
                status = safe_to_provision()
                with ui.config_lock:
                    config,port=config_and_port(data, status)
                    if device_id not in config['devices']:return {'error':'Register the device first'},404
                    credential=ui.device_credential_manager.credential_status(device_id)
                    if credential['configured'] and not data['rotate_credential']:return {'error':'Explicit credential replacement is required for an existing device'},409
                    with ESP32Provisioner(port) as serial:
                        current=serial.identify()
                        if current['device_id']!=data['expected_device_id']:return {'error':'Physical device identity changed. Probe again before provisioning.'},409
                        if current['device_id'] and current['device_id']!=device_id and not data['replace_identity']:return {'error':'Confirm replacing the physical device identity'},409
                        ui.device_credential_manager.provision_token(device_id,lambda token:serial.save(settings,device_id,token),rotate=data['rotate_credential'])
            return {'status':'saved','device_id':device_id,'restart_device_required':True,
                    'message':'Configuration and server credential saved. Power-cycle or reset ESP32-CAM, then verify connectivity.'},200
        except ValueError as exc:return error(exc,400)
        except ProvisioningError as exc:return error(exc,409)
        except Exception:
            # The device may have saved NVS before a server-side store failure.
            # Never log exception text or request payloads containing secrets.
            return {'error':'Provisioning failed or server token commit could not be confirmed. Power-cycle the device, check credentials and provision again.'},503
    @app.post('/api/v1/devices/<device_id>/provisioning/verify')
    @require_login
    @require_csrf
    def verify_device(device_id):
        if not DEVICE_ID.fullmatch(device_id):return {'error':'Invalid device ID'},400
        if not verify_lock.acquire(blocking=False):return {'error':'Another verification is running'},429
        try:
            with manager.lock:
                status=manager.status()
                if not status['ready'] or device_id not in ui.runtime_config['devices']:
                    return {'error':'Apply saved configuration and start the ROS backend first'},409
                generation=status['generation']
                marker=ui.device_credential_manager.credential_marker(device_id)
                if marker is None:return {'error':'Device has no active credential'},409
            # Receiver reports a poll as online for at most 20 seconds. A poll
            # already present at the beginning must expire before we verify.
            # Do not hold a lifecycle or configuration lock during the wait.
            time.sleep(21.0)
            with manager.lock:
                status=manager.status()
                if not status['ready'] or status['generation']!=generation:
                    return {'error':'ROS backend changed during verification. Try again.'},409
                if ui.device_credential_manager.credential_marker(device_id)!=marker:
                    return {'error':'Device credential changed during verification. Try again.'},409
                result=ui.ros_adapter.get_client_status(device_id)
                if result.known and result.status in ('polling','receiving'):
                    return {'verified':True,'status':result.status,'message':'Fresh authenticated ESP32 heartbeat received.'}
                return {'verified':False,'status':result.status if result.known else 'unknown',
                        'message':'No fresh authenticated heartbeat. Check ESP32 restart, Wi-Fi, server LAN address, port, token and firewall.'}
        except Exception:return {'error':'Cannot verify authenticated connectivity'},503
        finally:verify_lock.release()
