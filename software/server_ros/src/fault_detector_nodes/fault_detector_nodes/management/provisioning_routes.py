"""Local authenticated USB provisioning; only fixed firmware commands are sent."""
from pathlib import Path
import threading
import time
from flask import g,request,redirect,render_template
from serial_provisioner import (ESP32Provisioner,ProvisioningError,discover_ports,protected_ports,
                               select_port,validate_settings,DEVICE_ID)


def register_provisioning_routes(ui,require_login,require_csrf):
    app=ui.app;manager=ui.system_manager
    verify_lock=threading.Lock()
    def safe_to_provision():
        status=manager.status(sessions=True)
        if status['state'] not in ('stopped','running','failed') or status['active_sessions']!=[]:
            raise ProvisioningError('End active monitoring sessions or stop the backend before provisioning. Unknown session state is not safe.')
        if status['state']=='failed' and status.get('unit_active') is not False:
            raise ProvisioningError('Stop the failed ROS backend before provisioning')
    def config_and_port(data):
        config=ui.config_manager.load()
        if data.get('confirm_esp32') is not True:raise ValueError('Confirm this physical USB device is the ESP32-CAM, not a printer')
        return config,select_port(data.get('port'),protected_ports(config,ui.runtime_config))
    def body(fields):
        if not request.is_json or request.content_length is None or request.content_length>8192:raise ValueError('Invalid request body')
        data=request.get_json(silent=True)
        if not isinstance(data,dict) or set(data)!=set(fields):raise ValueError('Invalid request fields')
        return data
    def error(exc,status):return {'error':str(exc)},status
    @app.get('/provisioning')
    def provisioning_page():
        if g.admin_setup_required:return redirect('/setup')
        if not g.admin_authenticated:return redirect('/login')
        return render_template('provisioning.html')
    @app.get('/api/v1/provisioning/ports')
    @require_login
    def provisioning_ports():
        try:
            with manager.lock,ui.config_lock:
                config=ui.config_manager.load()
                excluded=protected_ports(config,ui.runtime_config)
                ports=[p for p in discover_ports() if str(Path(p['port']).resolve()) not in excluded]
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
            data=body({'port','confirm_esp32'})
            with manager.lock:
                safe_to_provision()
                with ui.config_lock:
                    config,port=config_and_port(data)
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
                       'expected_device_id','replace_identity','rotate_credential'})
            settings=validate_settings(data)
            if not DEVICE_ID.fullmatch(device_id):raise ValueError('Invalid device ID')
            if type(data['rotate_credential']) is not bool or type(data['replace_identity']) is not bool:raise ValueError('Invalid confirmation flags')
            if not isinstance(data['expected_device_id'],str) or (data['expected_device_id'] and not DEVICE_ID.fullmatch(data['expected_device_id'])):raise ValueError('Probe the physical ESP32 first')
            with manager.lock:
                safe_to_provision()
                with ui.config_lock:
                    config,port=config_and_port(data)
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
