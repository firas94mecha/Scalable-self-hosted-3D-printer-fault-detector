# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Read-only first-run and reinstall checks; never print configuration values."""
import os
from pathlib import Path
import sys

workspace = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(workspace / 'launcher'))
sys.path.insert(0, str(workspace / 'src/fault_detector_nodes/fault_detector_nodes/management'))
from bootstrap_local_config import check_private
from config_manager import ConfigManager


def validate():
    root = Path.home() / '.config/fault-detector'
    check_private(root, directory=True)
    check_private(root / 'web.env')
    config = Path(os.environ['FAULT_DETECTOR_CONFIG_FILE'])
    secrets = Path(os.environ['FAULT_DETECTOR_SECRETS_FILE'])
    credentials = Path(os.environ.get('FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE') or config.parent / 'device_credentials.json')
    admin = Path(os.environ.get('FAULT_DETECTOR_ADMIN_FILE') or root / 'admin.json')
    for path in (config, secrets, credentials, admin, admin.with_name('web_security.json')):
        if not path.is_absolute():
            raise ValueError('Private configuration paths must be absolute')
        if path == config or path.exists() or path.is_symlink():
            check_private(path)
    ConfigManager(str(config)).load()
    # Detect accidental reintroduction of system-first precedence, including web.env overrides.
    import cv2
    import setuptools
    import sympy
    for module, version in ((cv2, '4.11.0'), (setuptools, '79.0.1'), (sympy, '1.14.0')):
        if module.__version__ != version or not Path(module.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
            raise RuntimeError('Unexpected runtime dependency precedence')


if __name__ == '__main__':
    try:
        validate()
    except Exception:
        sys.exit('Private installation validation failed; no data was changed by validation.')
