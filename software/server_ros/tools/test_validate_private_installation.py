# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Private-installation checks with fake dependency modules; no ROS or hardware."""
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import validate_private_installation as validation
from bootstrap_local_config import bootstrap


class PrivateInstallationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.root = self.home / '.config/fault-detector'
        bootstrap(self.root)
        self.config = self.root / 'config.yaml'
        self.env = {'FAULT_DETECTOR_CONFIG_FILE': str(self.config),
                    'FAULT_DETECTOR_SECRETS_FILE': str(self.root / 'secrets.yaml')}
        modules = {}
        for name, version in (('cv2', '4.11.0'), ('setuptools', '79.0.1'), ('sympy', '1.14.0')):
            modules[name] = types.SimpleNamespace(__version__=version,
                __file__=str(Path(sys.prefix) / 'lib' / name / '__init__.py'))
        for context in (patch.dict(os.environ, self.env, clear=True),
                        patch.object(Path, 'home', return_value=self.home),
                        patch.dict(sys.modules, modules)):
            context.start()
            self.addCleanup(context.stop)

    def test_fresh_valid_without_optional_credentials(self):
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        validation.validate()
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_existing_environment_and_custom_config_preserved(self):
        custom = self.root / 'custom.yaml'
        self.config.rename(custom)
        os.environ['FAULT_DETECTOR_CONFIG_FILE'] = str(custom)
        (self.root / 'secrets.yaml').write_text('test-only sentinel')
        (self.root / 'secrets.yaml').chmod(0o600)
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        validation.validate()
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})

    def test_missing_existing_config_rejected_without_recreation(self):
        self.config.unlink()
        with self.assertRaises(FileNotFoundError):
            validation.validate()
        self.assertFalse(self.config.exists())

    def test_bad_config_rejected_without_replacement(self):
        self.config.write_text('schema_version: 99\n')
        with self.assertRaises((ValueError, TypeError)):
            validation.validate()
        self.assertEqual(self.config.read_text(), 'schema_version: 99\n')

    def test_public_credentials_rejected(self):
        secrets = self.root / 'secrets.yaml'
        secrets.write_text('test-only sentinel')
        secrets.chmod(0o644)
        with self.assertRaises(PermissionError):
            validation.validate()

    def test_symlink_config_rejected(self):
        other = self.root / 'other.yaml'
        self.config.rename(other)
        self.config.symlink_to(other)
        with self.assertRaises(PermissionError):
            validation.validate()

    def test_system_first_dependency_rejected(self):
        sys.modules['cv2'].__version__ = '4.6.0'
        with self.assertRaises(RuntimeError):
            validation.validate()


if __name__ == '__main__':
    unittest.main(verbosity=2)
