# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Compare validated saved settings with the exact configuration used by ROS."""


def compare_configurations(saved, applied):
    """Report semantic differences, not formatting changes or private values."""
    sections = [key for key in ('server','devices','monitors','printers') if saved[key] != applied[key]]
    return {
        'changed_sections':sections,
        'pending_devices':sorted(set(saved['devices'])-set(applied['devices'])),
        'removed_devices':sorted(set(applied['devices'])-set(saved['devices'])),
        'saved_device_count':len(saved['devices']),
        'applied_device_count':len(applied['devices']),
    }


def configuration_status(ui):
    manager=ui.system_manager
    with manager.lock:
        status=manager.status()
        with ui.config_lock, ui.secrets_lock:
            try:
                saved=ui.config_manager.load()
            except (OSError,ValueError,TypeError,KeyError):
                return {'state':'invalid','runtime_state':status['state'],'pending':None,
                        'message':'Saved configuration cannot be read or validated. Existing ROS settings are not changed.'}
            except Exception:
                return {'state':'invalid','runtime_state':status['state'],'pending':None,
                        'message':'Saved configuration cannot be read or validated.'}
            saved_telegram=any(m['alarms']['telegram'] for m in saved['monitors'].values())
            if saved_telegram:
                try:
                    saved_secrets=ui.secrets_manager.load()
                except Exception:
                    return {'state':'invalid','runtime_state':status['state'],'pending':None,
                            'saved_device_count':len(saved['devices']),
                            'message':'Telegram notifications are enabled but saved credentials are unavailable or invalid. Configure them or disable Telegram before applying.'}
            else:
                saved_secrets=None
            if not status['ready'] or ui.runtime_config is None:
                return {'state':'not_applied' if status['state']=='stopped' else 'unverified',
                        'runtime_state':status['state'],'pending':None,
                        'saved_device_count':len(saved['devices']),'applied_device_count':None,
                        'message':'Settings are saved. Start the backend in System to apply them.' if status['state']=='stopped' else 'Saved settings are available, but the running configuration cannot be verified yet.'}
            applied=ui.runtime_config
            changes=compare_configurations(saved,applied)
            applied_telegram=any(m['alarms']['telegram'] for m in applied['monitors'].values())
            if saved_telegram and applied_telegram:
                try:
                    from secrets_manager import SecretsManager
                    applied_secrets=SecretsManager(str(manager.secret_snapshot)).load()
                except Exception:
                    return {'state':'unverified','runtime_state':status['state'],'pending':None,
                            'message':'Applied Telegram credentials cannot be verified.'}
                if saved_secrets != applied_secrets:
                    changes['changed_sections'].append('telegram_credentials')
            pending=bool(changes['changed_sections'])
            return {'state':'pending' if pending else 'applied','runtime_state':status['state'],'pending':pending,
                    **changes,'message':'Saved changes require a ROS restart. Open System to apply.' if pending else 'Saved monitoring settings match the running backend.'}


def register_configuration_lifecycle(ui,require_login):
    @ui.app.get('/api/v1/config/status')
    @require_login
    def get_configuration_lifecycle():
        return configuration_status(ui)
