# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Manage one ROS launch in a dedicated user-systemd unit; never shell or sudo."""
import fcntl
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import tempfile
import threading
import time
from urllib.request import build_opener, ProxyHandler
from collections import Counter
from config_manager import ConfigManager
from secrets_manager import SecretsManager

NODE_NAMES = {'http_receiver','http_receiver_node','alarm_manager','vision_detector','vision_detector_node',
              'filament_monitor','printer_motion_detector','printer_motion_service','fault_manager','printer_controller'}


def expected_nodes(config):
    nodes = {('http_receiver','/'), ('alarm_manager','/')}
    for mid, monitor in config['monitors'].items():
        ns = '/' + mid
        nodes.update((n, ns) for n in ('vision_detector','filament_monitor','printer_motion_detector','fault_manager'))
        pid = monitor['printer_id']
        if pid and config['printers'][pid]['backend'] != 'none':
            nodes.add(('printer_controller', ns))
    return nodes


def expected_services(config):
    names = {'/get_client_status','/get_alarm_status','/acknowledge_alarm'}
    for mid, monitor in config['monitors'].items():
        names.update(f'/{mid}/{suffix}' for suffix in ('monitoring/status','monitoring/start','monitoring/end',
                     'get_active_faults','fault_reset','vision/ready','is_printer_moving'))
        pid = monitor['printer_id']
        if pid and config['printers'][pid]['backend'] != 'none':
            names.update(f'/{mid}/{suffix}' for suffix in ('printer_status','resume_printer','printer/ready'))
    return names


def private_directory(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise PermissionError('Runtime directory must be private and user-owned')


def private_write(path, text):
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)
    finally:
        if tmp: tmp.unlink(missing_ok=True)


class UserUnit:
    # One managed launch per Linux user, independent of the browser and Flask lifetime.
    name = 'fault-detector-monitoring.service'
    def run(self, args, timeout=8):
        return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, text=True, timeout=timeout, check=False)

    def state(self):
        result = self.run(['/usr/bin/systemctl','--user','show',self.name,
                          '--property=LoadState,ActiveState,SubState,Result,MainPID,InvocationID'])
        fields = dict(line.split('=',1) for line in result.stdout.splitlines() if '=' in line)
        if fields.get('LoadState') == 'not-found':
            return {'ActiveState':'inactive','LoadState':'not-found'}
        if result.returncode or fields.get('ActiveState') not in {'active','inactive','failed','activating','deactivating','reloading'}:
            raise RuntimeError('User systemd is unavailable; check systemctl --user status')
        return fields

    def start(self, config, secrets, credentials):
        ros2 = shutil.which('ros2')
        if not ros2:
            raise RuntimeError('ROS environment is not loaded')
        self.run(['/usr/bin/systemctl','--user','reset-failed',self.name])
        args = ['/usr/bin/systemd-run','--user','--unit='+self.name,'--service-type=exec','--expand-environment=no',
                '--property=KillMode=mixed','--property=KillSignal=SIGINT','--property=TimeoutStopSec=40s',
                '--property=Restart=no','--property=UMask=0077','--property=WorkingDirectory='+str(config.parent)]
        # Pass only runtime-related environment values, not administrator or application secrets.
        for key in ('PATH','PYTHONPATH','VIRTUAL_ENV','AMENT_PREFIX_PATH','COLCON_PREFIX_PATH','CMAKE_PREFIX_PATH',
                    'LD_LIBRARY_PATH','ROS_DISTRO','ROS_VERSION','ROS_PYTHON_VERSION','ROS_DOMAIN_ID','ROS_LOCALHOST_ONLY',
                    'ROS_AUTOMATIC_DISCOVERY_RANGE','ROS_STATIC_PEERS','RMW_IMPLEMENTATION','CYCLONEDDS_URI',
                    'FASTRTPS_DEFAULT_PROFILES_FILE','FASTDDS_DEFAULT_PROFILES_FILE','CUDA_VISIBLE_DEVICES','HOME'):
            if key in os.environ:
                args.append('--setenv='+key+'='+os.environ[key])
        args += [ros2,'launch','fault_detector_nodes','launch.py',
                 'config_file:='+str(config),'secrets_file:='+str(secrets),'device_credentials_file:='+str(credentials)]
        result = self.run(args, timeout=15)
        if result.returncode:
            raise RuntimeError('ROS launch could not be started; inspect the user unit journal')

    def stop(self):
        result = self.run(['/usr/bin/systemctl','--user','stop',self.name], timeout=50)
        if result.returncode:
            raise RuntimeError('Could not stop ROS; inspect the user unit journal')


class ROSSystemManager:
    START_TIMEOUT = 120
    STOP_DISCOVERY_TIMEOUT = 30
    def __init__(self, ui, unit=None):
        self.ui = ui
        self.unit = unit or UserUnit()
        self.lock = threading.RLock()
        self.root = Path(ui.config_yaml_path).expanduser().resolve().parent / '.ros-runtime'
        self.snapshot = self.root / 'config.yaml'
        self.secret_snapshot = self.root / 'secrets.yaml'
        self.metadata = self.root / 'owner.json'
        self.owner = str(Path(ui.config_yaml_path).expanduser().resolve())
        self.credentials = Path(ui.device_credential_manager.path).expanduser().resolve()
        self.executor = None
        self.thread = None
        self.worker = None
        self.adapter_ids = None
        self.generation = None
        self.error = None
        self.started_at = None
        self.desired = False
        self.deadline = None
        self.phase = None
        self._snapshot_config = None
        self._stop_verification_pending = False

    def _replace_adapter(self, ids):
        ids = tuple(sorted(ids))
        if self.adapter_ids == ids and self.ui.ros_adapter is not None:
            return
        self._close_adapter()
        from dashboard_ros_adapter import DashboardROSAdapter
        from rclpy.executors import SingleThreadedExecutor
        self.ui.ros_adapter = DashboardROSAdapter(ids)
        self.executor = SingleThreadedExecutor()
        self.executor.add_node(self.ui.ros_adapter)
        self.thread = threading.Thread(target=self.executor.spin, daemon=True, name='dashboard-ros')
        self.thread.start()
        self.adapter_ids = ids

    def _close_adapter(self):
        self.ui.runtime_config = None
        if self.executor is not None:
            self.executor.shutdown()
            self.thread.join()
            self.ui.ros_adapter.destroy_node()
        self.ui.ros_adapter = None
        self.executor = self.thread = self.adapter_ids = None

    def attach(self):
        with self.lock:
            self._replace_adapter(())

    def close(self):
        # ROS unit intentionally survives normal Web UI shutdown.
        if self.worker is not None and self.worker.is_alive():
            self.worker.join()
        with self.lock:
            self._close_adapter()

    def _graph(self):
        if self.ui.ros_adapter is None:
            raise RuntimeError('ROS discovery unavailable')
        return Counter((n, ns) for n, ns in self.ui.ros_adapter.get_node_names_and_namespaces() if n in NODE_NAMES)

    def _load_snapshot(self, unit=None):
        private_directory(self.root)
        owner = json.loads(self.metadata.read_text(encoding='utf-8'))
        if not isinstance(owner,dict) or owner.get('config_file') != self.owner or owner.get('credentials_file') != str(self.credentials) or (unit is not None and (not unit.get('InvocationID') or owner.get('invocation_id') != unit['InvocationID'])):
            raise RuntimeError('Running unit belongs to a different configuration')
        return ConfigManager(str(self.snapshot)).load()

    def _prepare_snapshot(self):
        private_directory(self.root)
        with self.ui.config_lock, self.ui.secrets_lock:
            config = self.ui.config_manager.load()
            secrets_needed = any(m['alarms']['telegram'] for m in config['monitors'].values())
            if secrets_needed:
                secrets = self.ui.secrets_manager.load()
                SecretsManager(str(self.secret_snapshot)).save({'telegram':{'bot_token':secrets['token'],'chat_id':secrets['chat_id']}})
            else:
                self.secret_snapshot.unlink(missing_ok=True)
            ConfigManager(str(self.snapshot)).save(config)
            private_write(self.metadata,json.dumps({'config_file':self.owner,'credentials_file':str(self.credentials)}))
        return config

    @staticmethod
    def _receiver_host(config):
        host = config['server']['receiver']['host']
        return '127.0.0.1' if host in ('0.0.0.0','localhost') else host

    def _port_free(self, config):
        receiver = config['server']['receiver']
        # Bind preflight catches occupied listeners before launching, including wildcard bindings.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            sock.bind((receiver['host'],receiver['port']))

    def _http_ready(self, config):
        host = self._receiver_host(config)
        port = config['server']['receiver']['port']
        try:
            with build_opener(ProxyHandler({})).open(f'http://{host}:{port}/health',timeout=0.5) as response:
                return json.loads(response.read(512)) == {'component':'fault-detector-receiver','status':'ok'}
        except (OSError,ValueError):
            return False

    def _status(self):
        if self.phase in ('starting','stopping','restarting'):
            return {'state':self.phase,'message':'Operation in progress','ready':False,'active_sessions':None}
        try:
            unit = self.unit.state()
            state = unit['ActiveState']
            graph = self._graph()
            if state in ('inactive','failed'):
                self.ui.runtime_config = None
                self._snapshot_config = None
                self.generation = None
                self._replace_adapter(())
                if graph:
                    return {'state':'external','message':'Fault Detector ROS nodes exist outside a confirmed managed unit. Stop them in their original terminal.','ready':False,'active_sessions':None}
                if state == 'inactive' and self._stop_verification_pending:
                    # A successful systemd stop may outlive the DDS verification window.
                    self.error = None
                    self._stop_verification_pending = False
                if self.desired or state == 'failed':
                    self.error = self.error or 'ROS launch exited unexpectedly; inspect the journal.'
                self.desired = False
                return {'state':'failed' if self.error else 'stopped','message':self.error or 'ROS monitoring backend is stopped','ready':False,'active_sessions':[],'unit_active':False}
            if state == 'deactivating':
                self.ui.runtime_config = None
                return {'state':'stopping','message':'User unit is stopping','ready':False,'active_sessions':None}
            self._stop_verification_pending = False
            config = self._load_snapshot(unit)
            self._snapshot_config = config
            generation = unit.get('InvocationID') or unit.get('MainPID')
            if generation != self.generation:
                # Clear images and subscriptions even when the monitor ID set is unchanged.
                self._close_adapter()
                self.generation = generation
                self.deadline = time.monotonic()+self.START_TIMEOUT
            self._replace_adapter(config['monitors'])
            graph = self._graph()
            expected = expected_nodes(config)
            services = {n for n,_ in self.ui.ros_adapter.get_service_names_and_types()}
            missing_nodes = sorted(f'{ns.rstrip("/")}/{n}' for n,ns in expected if graph[(n,ns)] != 1)
            unexpected_nodes = sorted(f'{ns.rstrip("/")}/{n}' for n,ns in graph if (n,ns) not in expected or graph[(n,ns)] != 1)
            missing_services = sorted(expected_services(config)-services)
            http = self._http_ready(config)
            ready = state == 'active' and not missing_nodes and not unexpected_nodes and not missing_services and http
            if ready:
                self.ui.runtime_config = config
                self.desired = True
                self.error = None
                self.deadline = None
                return {'state':'running','message':'ROS nodes, services and receiver are ready','ready':True,
                        'active_sessions':None,'generation':generation,'unit_active':True}
            self.ui.runtime_config = None
            if self.deadline is None:
                self.deadline = time.monotonic()+self.START_TIMEOUT
            failed = bool(unexpected_nodes) or time.monotonic() >= self.deadline
            return {'state':'failed' if failed else 'starting','ready':False,'active_sessions':None,
                    'message':'ROS readiness failed; stop or restart the managed unit.' if failed else 'Waiting for ROS nodes, services and HTTP receiver',
                    'unit_active':True,'missing_nodes':missing_nodes,'unexpected_nodes':unexpected_nodes,'missing_services':missing_services,'receiver_ready':http}
        except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError,TypeError):
            self.ui.runtime_config = None
            return {'state':'unavailable','ready':False,'active_sessions':None,'message':'Cannot verify managed ROS state or ownership. Check user systemd, runtime files and ROS environment.'}

    def status(self, sessions=False):
        with self.lock:
            result = self._status()
            if sessions and result['ready']:
                active = []
                try:
                    for mid in self.ui.runtime_config['monitors']:
                        if self.ui.ros_adapter.get_monitoring_status(mid,timeout=0.6).active:
                            active.append(mid)
                    result['active_sessions'] = active
                except Exception:
                    result['active_sessions'] = None
            return result

    def safe_stopped(self):
        with self.lock:
            state = self._status()['state']
            return state in ('stopped','failed') and self.unit.state()['ActiveState'] in ('inactive','failed') and not self._graph()

    def request(self, operation, confirmed=False):
        with self.lock:
            if operation not in ('start','stop','restart'):
                raise ValueError('Unknown system operation')
            if self.worker is not None and self.worker.is_alive():
                raise RuntimeError('A system operation is already in progress')
            status = self.status(sessions=True)
            if status['state'] in ('external','unavailable','stopping'):
                raise RuntimeError(status['message'])
            unit_active = self.unit.state()['ActiveState'] not in ('inactive','failed')
            if unit_active:
                # Verify that this installation owns the existing unit before stopping it.
                self._load_snapshot(self.unit.state())
            if operation == 'start' and unit_active:
                raise RuntimeError('ROS is already starting or running')
            if operation == 'stop' and not unit_active:
                raise RuntimeError('ROS is already stopped')
            if unit_active and operation != 'start' and not confirmed and status['active_sessions'] != []:
                raise PermissionError('Monitoring is active or cannot be verified. Confirm interruption first.')
            self.phase = {'start':'starting','stop':'stopping','restart':'restarting'}[operation]
            self.ui.runtime_config = None
            self.error = None
            self._stop_verification_pending = False
            self.worker = threading.Thread(target=self._operate,args=(operation,unit_active),daemon=True,name='ros-system-operation')
            self.worker.start()

    def _operate(self, operation, unit_active):
        fd = None
        stage = "acquire the ROS lifecycle lock"
        try:
            # Serialize cooperating Web UI processes, including snapshot replacement.
            lock_dir = Path.home()/'.local/state/fault-detector'
            private_directory(lock_dir)
            fd = os.open(lock_dir/'ros-lifecycle.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW|os.O_NONBLOCK,0o600)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise PermissionError('Invalid lifecycle lock')
            fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
            stage = "verify the existing user unit"
            current = self.unit.state()
            if (current['ActiveState'] not in ('inactive','failed')) != unit_active:
                raise RuntimeError('ROS state changed before operation')
            if unit_active:
                self._load_snapshot(current)
            if unit_active and operation in ('stop','restart'):
                stage = "stop the managed ROS unit"
                self.unit.stop()
                stage = "verify that the managed ROS unit is inactive"
                if self.unit.state()['ActiveState'] != 'inactive':
                    raise RuntimeError('Managed ROS unit did not become inactive')
                if operation == 'stop':
                    with self.lock:
                        self.desired = False
                        self.generation = None
                        self._snapshot_config = None
                        stage = "remove the stopped unit's secret snapshot"
                        self.secret_snapshot.unlink(missing_ok=True)
                        # Only an explicitly successful stop may recover from late discovery.
                        self._stop_verification_pending = True
                stage = "verify ROS discovery after shutdown"
                deadline = time.monotonic()+self.STOP_DISCOVERY_TIMEOUT
                while time.monotonic()<deadline:
                    with self.lock:
                        if not self._graph(): break
                    time.sleep(.3)
                else: raise RuntimeError('ROS nodes remain visible after shutdown')
            if operation in ('start','restart'):
                # Allow DDS discovery to settle before claiming an empty graph.
                time.sleep(1.5)
                if self.unit.state()['ActiveState'] not in ('inactive','failed'):
                    raise RuntimeError('Another managed unit is running')
                with self.lock:
                    if self._graph(): raise RuntimeError('Existing ROS nodes detected; stop external launch first')
                    stage = "validate and snapshot saved configuration"
                    config = self._prepare_snapshot()
                    stage = "bind the configured receiver address and port (possibly occupied)"
                    self._port_free(config)
                    stage = "prepare the dashboard ROS adapter"
                    self._close_adapter()
                    self._replace_adapter(config['monitors'])
                    self.generation = None
                    self.deadline = time.monotonic()+self.START_TIMEOUT
                stage = "start the user systemd ROS unit"
                self.unit.start(self.snapshot,self.secret_snapshot,self.credentials)
                with self.lock:
                    stage = "record the launched unit invocation"
                    invocation = self.unit.state().get('InvocationID')
                    if not invocation: raise RuntimeError('No unit invocation ID')
                    private_write(self.metadata,json.dumps({'config_file':self.owner,'credentials_file':str(self.credentials),'invocation_id':invocation}))
                    self.desired = True
            else:
                with self.lock:
                    self.desired = False
                    self.generation = None
                    stage = "reset the dashboard ROS adapter after shutdown"
                    self._stop_verification_pending = False
                    self._close_adapter()
                    self._replace_adapter(())
        except Exception:
            with self.lock:
                self.error = f'Unable to {stage}. Check saved configuration and the user unit journal.'
                self.desired = False
        finally:
            if fd is not None: os.close(fd)
            with self.lock: self.phase = None
