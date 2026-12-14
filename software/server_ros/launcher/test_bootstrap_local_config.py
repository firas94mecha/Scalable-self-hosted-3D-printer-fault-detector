# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from bootstrap_local_config import bootstrap

class BootstrapTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)/'fault detector'
    def test_fresh(self):
        bootstrap(self.root)
        self.assertEqual(self.root.stat().st_mode&0o777,0o700)
        for name in ('web.env','config.yaml'):self.assertEqual((self.root/name).stat().st_mode&0o777,0o600)
        self.assertIn('devices: {}',(self.root/'config.yaml').read_text());self.assertFalse((self.root/'secrets.yaml').exists())
        self.assertIn('FAULT_DETECTOR_CONFIG_FILE=',(self.root/'web.env').read_text())
    def test_interrupted_bootstrap_preserves_existing_config(self):
        bootstrap(self.root)
        config=self.root/'config.yaml';before=config.read_bytes();inode=config.stat().st_ino
        (self.root/'web.env').unlink()
        bootstrap(self.root)
        self.assertEqual(config.read_bytes(),before)
        self.assertEqual(config.stat().st_ino,inode)
        self.assertTrue((self.root/'web.env').is_file())
    def test_existing_preserved(self):
        bootstrap(self.root);env=self.root/'web.env';env.write_text('CUSTOM=1\n');config=self.root/'config.yaml';config.write_text('custom')
        bootstrap(self.root);self.assertEqual(env.read_text(),'CUSTOM=1\n');self.assertEqual(config.read_text(),'custom')
    def test_unsafe_directory(self):
        self.root.mkdir(mode=0o755)
        with self.assertRaises(PermissionError):bootstrap(self.root)
    def test_symlink(self):
        self.root.mkdir(mode=0o700);(self.root/'web.env').symlink_to('/tmp/not-a-config')
        with self.assertRaises(PermissionError):bootstrap(self.root)
    def test_existing_account_missing_config(self):
        self.root.mkdir(mode=0o700);(self.root/'admin.json').touch()
        with self.assertRaises(RuntimeError):bootstrap(self.root)
        self.assertFalse((self.root/'config.yaml').exists())

    def test_existing_secrets_missing_config(self):
        self.root.mkdir(mode=0o700);(self.root/'secrets.yaml').touch()
        with self.assertRaises(RuntimeError):bootstrap(self.root)
        self.assertFalse((self.root/'config.yaml').exists())
    def test_existing_runtime_missing_config(self):
        self.root.mkdir(mode=0o700);(self.root/'.ros-runtime').mkdir()
        with self.assertRaises(RuntimeError):bootstrap(self.root)
        self.assertFalse((self.root/'config.yaml').exists())

if __name__=='__main__':unittest.main(verbosity=2)
