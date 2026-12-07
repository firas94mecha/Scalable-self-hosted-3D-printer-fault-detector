# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Flask integration: runtime commands use applied topology, not saved YAML."""
from functools import wraps
from flask import request, g, redirect, render_template
from ros_system_manager import ROSSystemManager

RUNTIME_ENDPOINTS = {'get_device_status','get_latest_image','get_image_metadata','get_active_faults',
    'get_alarm_status','acknowledge_alarm','get_printer_status','reset_monitor_faults',
    'resume_printer','get_monitoring_status','start_monitoring','end_monitoring'}
MUTATIONS = {'acknowledge_alarm','reset_monitor_faults','resume_printer','start_monitoring','end_monitoring'}


def register_system_routes(ui, require_login, require_csrf):
    app = ui.app
    manager = ui.system_manager = ROSSystemManager(ui)

    @app.get('/system')
    def system_page():
        if g.admin_setup_required: return redirect('/setup')
        if not g.admin_authenticated: return redirect('/login')
        return render_template('system.html')

    @app.get('/api/v1/system/status')
    @require_login
    def system_status():
        status = manager.status(sessions=True)
        status['diagnostic_command'] = 'journalctl --user -u fault-detector-monitoring.service -n 80 --no-pager'
        return status

    @app.get('/api/v1/runtime/config')
    @require_login
    def runtime_configuration():
        with manager.lock:
            status = manager.status()
            return {'config':ui.runtime_config if status['ready'] else None,
                    'state':status['state'], 'generation':status.get('generation'), 'message':status['message']}

    @app.post('/api/v1/system/<operation>')
    @require_login
    @require_csrf
    def system_operation(operation):
        body = request.get_json(silent=True)
        if not isinstance(body,dict) or set(body)-{'confirm_interruption'} or type(body.get('confirm_interruption',False)) is not bool:
            return {'error':'Invalid operation request'},400
        if operation not in ('start','stop','restart'):
            return {'error':'Unknown operation'},404
        try:
            manager.request(operation,body.get('confirm_interruption',False))
        except PermissionError as exc:
            return {'error':str(exc),'confirmation_required':True},409
        except (OSError,ValueError,RuntimeError,KeyError):
            return {'error':'Operation not available. Refresh System status and check diagnostics.'},409
        return {'status':'accepted'},202

    # Keep a single operation lock across service requests and adapter replacement.
    # Existing login/CSRF checks still run; anonymous calls never acquire it.
    def guarded(name, view):
        @wraps(view)
        def inner(*args, **kwargs):
            with manager.lock:
                status = manager.status()
                if not status['ready']:
                    return {'error':'ROS monitoring backend is not ready'},503
                supplied = request.headers.get('X-ROS-Generation')
                if supplied is not None and supplied != status.get('generation'):
                    return {'error':'ROS runtime changed. Refresh the dashboard.'},409
                if name in MUTATIONS:
                    if supplied != status.get('generation'):
                        return {'error':'ROS runtime changed. Refresh the dashboard before issuing commands.'},409
                    with ui.config_lock:
                        if name in ('start_monitoring','resume_printer'):
                            mid = kwargs.get('monitor_id')
                            try:
                                saved = ui.config_manager.load()
                            except Exception:
                                return {'error':'Saved configuration is missing or invalid'},503
                            applied = ui.runtime_config
                            monitor = applied['monitors'].get(mid)
                            if monitor is None or saved['monitors'].get(mid) != monitor:
                                return {'error':'Configuration changed; apply saved settings first'},409
                            pid = monitor['printer_id']
                            if pid and saved['printers'].get(pid) != applied['printers'].get(pid):
                                return {'error':'Printer association or settings changed; apply saved settings first'},409
                            device = next((d for d,v in applied['devices'].items() if v['monitor_id']==mid),None)
                            if device is None or saved['devices'].get(device) != applied['devices'].get(device):
                                return {'error':'Device configuration changed; apply saved settings first'},409
                            if name == 'start_monitoring':
                                try:
                                    result = ui.ros_adapter.get_client_status(device)
                                    credential = ui.device_credential_manager.credential_status(device)
                                    if not result.known or result.status not in ('polling','receiving') or not credential['configured'] or credential['revoked']:
                                        return {'error':'Wait for an authenticated ESP32 connection'},409
                                except Exception:
                                    return {'error':'Cannot verify device connectivity'},503
                        return view(*args, **kwargs)
                return view(*args, **kwargs)
        return require_login(require_csrf(inner) if name in MUTATIONS else inner)

    for name in RUNTIME_ENDPOINTS:
        app.view_functions[name] = guarded(name,app.view_functions[name])

    original_delete = app.view_functions['delete_device']
    @wraps(original_delete)
    def guarded_delete(*args,**kwargs):
        with manager.lock:
            return original_delete(*args,**kwargs)
    app.view_functions['delete_device'] = require_login(require_csrf(guarded_delete))
