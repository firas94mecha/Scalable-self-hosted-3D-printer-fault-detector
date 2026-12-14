#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Integration test: run only against a retained isolated Stage 2 or Stage 8 installation.

No production home or workspace is used. Recovery is an explicit simulation of
an interrupted dependency install, not an actual power loss or SIGKILL test.
"""
import argparse
import os
from pathlib import Path
import secrets
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def snapshot(root):
    """Keep private bytes and modes in memory only, never print them."""
    result = {}
    for path in sorted(root.rglob('*')):
        info = path.lstat()
        require(not path.is_symlink() and info.st_uid == os.getuid(),
                'Unexpected symlink or owner in synthetic fixture')
        mode = stat.S_IMODE(info.st_mode)
        require(not mode & 0o077, 'Fixture is not private')
        if stat.S_ISDIR(info.st_mode):
            value = None
        else:
            require(stat.S_ISREG(info.st_mode), 'Unexpected fixture file type')
            value = path.read_bytes()
        result[str(path.relative_to(root))] = (mode, info.st_uid, value)
    return result


def seed_fixture(workspace, home):
    sys.path.insert(0, str(workspace / 'launcher'))
    sys.path.insert(0, str(workspace / 'src/fault_detector_nodes/fault_detector_nodes/management'))
    from bootstrap_local_config import bootstrap
    from config_manager import ConfigManager
    from admin_account_manager import AdminAccountManager
    from admin_web_security import AdminWebSecurity
    from device_credential_manager import DeviceCredentialManager
    from secrets_manager import SecretsManager

    root = home / '.config/fault-detector'
    bootstrap(root)
    config = root / 'config.yaml'
    # Exercise a valid nondefault configuration path, not only default bootstrap.
    custom = root / 'custom-config.yaml'
    config.rename(custom)
    manager = ConfigManager(str(custom))
    manager.register_printer('reinstall_mock', {'backend': 'mock'})
    registered = manager.register_device('reinstall_device')
    manager.associate_printer(registered['devices']['reinstall_device']['monitor_id'], 'reinstall_mock')
    admin = AdminAccountManager(str(root / 'admin.json'))
    security = AdminWebSecurity(admin)
    password = secrets.token_urlsafe(24)
    security.prepare()
    security.complete_setup(security.local_setup_token(), password)
    credentials = DeviceCredentialManager(str(root / 'device_credentials.json'))
    token = credentials.issue_token('reinstall_device')
    # Deliberately fake credentials; never contact Telegram.
    secret_store = SecretsManager(str(root / 'secrets.yaml'))
    secret_store.save({'telegram': {'bot_token': '0:synthetic_test_only', 'chat_id': '0'}})
    runtime = root / '.ros-runtime'
    runtime.mkdir(mode=0o700)
    shutil.copy2(custom, runtime / 'config.yaml')
    shutil.copy2(root / 'secrets.yaml', runtime / 'secrets.yaml')
    dds = root / 'test-dds.xml'
    dds.write_text('<CycloneDDS/>\n')
    # DDS file is a preservation fixture only, not a validated DDS configuration.
    env = root / 'web.env'
    env.write_text(''.join(f'{key}={shlex.quote(str(value))}\n' for key, value in {
        'FAULT_DETECTOR_CONFIG_FILE': custom,
        'FAULT_DETECTOR_SECRETS_FILE': root / 'secrets.yaml',
        'FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE': root / 'device_credentials.json',
        'ROS_DOMAIN_ID': '42',
        'CYCLONEDDS_URI': dds.as_uri(),
    }.items()))

    def verify():
        current = manager.load()
        require(current['devices']['reinstall_device']['monitor_id'] in current['monitors'], 'Device missing')
        require(current['monitors'][current['devices']['reinstall_device']['monitor_id']]['printer_id'] == 'reinstall_mock', 'Association missing')
        require(admin.authenticate(password) is not None, 'Administrator authentication changed')
        require(not security.setup_required(), 'Administrator setup reopened')
        require(credentials.authenticate('reinstall_device', token), 'Device credential changed')
        require(secret_store.load()['token'] == '0:synthetic_test_only', 'Telegram fixture changed')
    verify()
    return root, verify


def copy_recovery_source(repository, target):
    target.mkdir(mode=0o700)
    workspace = target / 'software/server_ros'
    workspace.mkdir(parents=True, mode=0o700)
    source = repository / 'software/server_ros'
    for name in ('src', 'launcher', 'tools'):
        tree = source / name
        require(not tree.is_symlink(), 'Unexpected source symlink')
        for path in tree.rglob('*'):
            require(not path.is_symlink(), 'Unexpected source symlink')
        shutil.copytree(tree, workspace / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    for name in ('requirements.txt', 'setup.sh'):
        require(not (source / name).is_symlink(), 'Unexpected source symlink')
        shutil.copy2(source / name, workspace / name)
    require(not (repository / 'install.sh').is_symlink(), 'Unexpected installer symlink')
    shutil.copy2(repository / 'install.sh', target / 'install.sh')
    return workspace


def test_preflight_error_propagation(workspace, evidence, env):
    """Fake Python: a rejected version check must never be masked by pip."""
    fake = evidence / 'preflight-fixture'
    (fake / 'tools').mkdir(parents=True, mode=0o700)
    (fake / '.venv/bin').mkdir(parents=True, mode=0o700)
    script = fake / 'tools/install_application.sh'
    shutil.copy2(workspace / 'tools/install_application.sh', script)
    (fake / '.venv/pyvenv.cfg').write_text('include-system-site-packages = true\n')
    python = fake / '.venv/bin/python3'
    python.write_text('#!/bin/sh\nif [ "$1" = "-" ]; then exit 1; fi\nexit 0\n')
    python.chmod(0o700)
    result = subprocess.run(['bash', str(script), '--preflight'], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    require(result.returncode != 0 and 'CPU environment validation failed' in result.stdout,
            'A failed version check was masked by a successful pip check')
    python.write_text('#!/bin/sh\nif [ "$1" = "-" ]; then exit 0; fi\nexit 1\n')
    result = subprocess.run(['bash', str(script), '--preflight'], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    require(result.returncode != 0 and 'broken dependencies' in result.stdout,
            'A failed pip check was not propagated')
    print('PASS: mocked interpreter and pip failures are not masked', flush=True)


def run(root):
    require(os.geteuid() != 0, 'Run as the normal user')
    require(root.is_dir() and not root.is_symlink() and root.resolve() == root,
            'Supply a real, absolute test directory')
    require(root.parent == Path.home().resolve() and root.name.startswith(('fd-full-install-test.', 'fd-final-install-test.')),
            'Only an isolated installation test directory under the real home is supported')
    repository = root / 'repository'
    workspace = repository / 'software/server_ros'
    venv = workspace / '.venv'
    require(Path(sys.prefix).resolve() == venv.resolve() and repository.resolve() == repository
            and workspace.resolve() == workspace and venv.resolve() == venv,
            'Run with the isolated installation Python, not production Python')
    require((workspace / 'install/local_setup.bash').is_file(), 'Stage 2.4 build missing')
    cache = root / 'home/.ros/rosdep'
    require(cache.is_dir() and cache.resolve().is_relative_to(root), 'Isolated rosdep cache missing')
    os.umask(0o077)
    evidence = Path(tempfile.mkdtemp(prefix='reliability.', dir=root))
    print(f'Reliability test directory retained: {evidence}', flush=True)
    home = evidence / 'home'
    for name in ('.config', '.cache', '.local/share', '.ros'):
        (home / name).mkdir(parents=True, mode=0o700)
    shutil.copytree(cache, home / '.ros/rosdep')
    env = dict(os.environ, HOME=str(home), XDG_CONFIG_HOME=str(home / '.config'),
               XDG_CACHE_HOME=str(home / '.cache'), XDG_DATA_HOME=str(home / '.local/share'))
    # Keep user-bus/session variables for the existing installer safety checks.
    for key in ('PYTHONPATH', 'PYTHONHOME', 'PYTHONUSERBASE', 'VIRTUAL_ENV', 'BASH_ENV', 'ENV'):
        env.pop(key, None)
    env['PATH'] = '/usr/sbin:/usr/bin:/sbin:/bin'
    env['PYTHONNOUSERSITE'] = '1'
    test_preflight_error_propagation(workspace, evidence, env)
    private, verify = seed_fixture(workspace, home)
    # Prepare the existing desktop entry without any system policy changes.
    subprocess.run(['bash', str(workspace / 'launcher/install_launcher.sh')], cwd=repository, env=env, check=True)
    desktop = home / '.local/share/applications/fault-detector.desktop'
    desktop_before = desktop.read_bytes()
    before = snapshot(private)
    packages = subprocess.check_output([str(venv / 'bin/python3'), '-m', 'pip', '--isolated', 'freeze', '--local'], env=env)
    # Install into synthetic HOME only. This is the already validated build/venv.
    subprocess.run(['bash', str(repository / 'install.sh'), '--desktop'], cwd=repository, env=env, check=True)
    require(snapshot(private) == before, 'Private files changed during reinstall')
    verify()
    after_packages = subprocess.check_output([str(venv / 'bin/python3'), '-m', 'pip', '--isolated', 'freeze', '--local'], env=env)
    require(packages == after_packages, 'Existing Python dependency versions changed')
    require(desktop.read_bytes() == desktop_before, 'Desktop entry changed during reinstall')
    print('PASS: reinstall preserved populated configuration, credentials, snapshots, DDS and package versions', flush=True)
    # Recovery uses a different source tree: no moving the working venv or build.
    recovery_repo = evidence / 'recovery-repository'
    recovery_ws = copy_recovery_source(repository, recovery_repo)
    incomplete = recovery_ws / '.venv'
    subprocess.run(['/usr/bin/python3', '-m', 'venv', '--system-site-packages', str(incomplete)], env=env, check=True)
    marker = incomplete / 'interrupted-test-sentinel'
    marker.write_text('synthetic interrupted installation\n')
    initial = marker.read_bytes()
    # A real incomplete environment may inherit packages from Ubuntu. Ensure it
    # cannot contain the required local CPU torch; use the actual validator.
    proc = subprocess.run(['bash', str(recovery_repo / 'install.sh')], cwd=recovery_repo, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    require(proc.returncode != 0 and 'CPU environment validation failed' in proc.stdout,
            'Installer did not reject incomplete environment at dependency preflight')
    require(marker.read_bytes() == initial and not (recovery_ws / 'build').exists()
            and snapshot(private) == before, 'Rejected installation modified existing state')
    print('PASS: incomplete environment rejected before build; private data and sentinel preserved', flush=True)
    # Explicit manual recovery action in the isolated test tree only.
    backup = recovery_ws / '.venv-interrupted-backup'
    incomplete.rename(backup)
    subprocess.run(['bash', str(recovery_repo / 'install.sh')], cwd=recovery_repo, env=env, check=True)
    require((backup / marker.name).read_bytes() == initial, 'Incomplete backup changed')
    require(snapshot(private) == before, 'Recovery modified private data')
    require(desktop.read_bytes() == desktop_before, 'Headless recovery changed desktop entry')
    verify()
    print('PASS: explicit recovery recreated valid environment; backup and private files preserved', flush=True)
    print('PASS: Stage 2.5 installation reliability validation.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('test_root', type=Path)
    args = parser.parse_args()
    try:
        run(args.test_root)
    except (RuntimeError, OSError, subprocess.CalledProcessError) as exc:
        # Do not expose subprocess output from failed private-state checks.
        sys.exit(f'FAIL: {exc}')
