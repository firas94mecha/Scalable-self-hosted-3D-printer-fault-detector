# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Run beside admin_account_manager.py and admin_web_security.py in the venv."""
from concurrent.futures import ThreadPoolExecutor
import multiprocessing
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
from werkzeug.security import generate_password_hash
from admin_account_manager import AdminAccountManager, AccountStateError
from admin_web_security import AdminWebSecurity


def reset_worker(path, password):
    AdminAccountManager(path).reset_password(password)


class WebSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manager = AdminAccountManager(str(Path(self.temp.name) / 'admin.json'))
        self.security = AdminWebSecurity(self.manager)

    def test_fresh_setup(self):
        key = self.security.prepare()
        self.assertEqual(len(key), 64)
        self.assertEqual(key, self.security.prepare())
        self.assertTrue(self.security.setup_required())
        self.assertEqual(stat.S_IMODE(self.security.path.stat().st_mode), 0o600)
        self.assertFalse(self.manager.path.exists())
        token = self.security.local_setup_token()
        with self.assertRaises(PermissionError):
            self.security.complete_setup('x' * 43, None)
        with self.assertRaises(ValueError):
            self.security.complete_setup(token, '')
        self.assertEqual(token, self.security.local_setup_token())
        self.security.complete_setup(token, 'a')
        self.assertFalse(self.security.setup_required())
        self.assertEqual(self.manager.authenticate('a'), 1)
        self.assertIsNone(self.security._load()['setup_token'])
        with self.assertRaises(AccountStateError):
            self.security.complete_setup(token, None)
        with self.assertRaises(AccountStateError):
            self.security.local_setup_token()
        self.assertEqual(key, self.security.prepare())

    def test_passwordless(self):
        self.security.prepare()
        self.security.complete_setup(self.security.local_setup_token(), None)
        self.assertFalse(self.manager.get_status()['password_enabled'])
        self.assertFalse(self.security.setup_required())

    def test_legacy(self):
        old = generate_password_hash('legacy', method='scrypt:32768:8:1', salt_length=16)
        key = self.security.prepare(old, 'old-secret')
        self.assertNotEqual(key, 'old-secret')
        self.assertFalse(self.security.setup_required())
        self.assertEqual(self.manager.authenticate('legacy'), 1)
        self.manager.change_password('legacy', 'changed')
        self.assertEqual(self.security.prepare(old, 'old-secret'), key)
        self.assertEqual(self.manager.authenticate('changed'), 2)
        self.assertIsNone(self.manager.authenticate('legacy'))

    def test_legacy_pbkdf2(self):
        old = generate_password_hash('legacy', method='pbkdf2:sha256:600000', salt_length=8)
        self.security.prepare(old, 'old-secret')
        self.assertEqual(self.manager.authenticate('legacy'), 1)

    def test_invalid_legacy(self):
        with self.assertRaises(ValueError):
            self.security.prepare('invalid', 'old-secret')
        self.assertFalse(self.security.path.exists())
        with self.assertRaises(AccountStateError):
            self.security.prepare(None, 'old-secret')
        self.assertFalse(self.security.path.exists())

    def test_missing_account_fails_closed(self):
        self.security.prepare()
        self.security.complete_setup(self.security.local_setup_token(), 'a')
        self.manager.path.unlink()
        for operation in (self.security.prepare, self.security.setup_required, self.security.local_setup_token):
            with self.assertRaises(AccountStateError):
                operation()
        with self.assertRaises(AccountStateError):
            self.security.prepare(generate_password_hash('old', method='scrypt:32768:8:1'), 'old-key')

    def test_corrupt_state_and_permissions(self):
        self.security.prepare()
        self.security.path.chmod(0o644)
        with self.assertRaises(PermissionError):
            self.security.prepare()
        self.security.path.chmod(0o600)
        self.security.path.write_text('{broken', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.security.prepare()
        self.assertEqual(self.security.path.read_text(), '{broken')

    def test_existing_account_without_key(self):
        self.manager.initialize('a')
        key = self.security.prepare()
        self.assertFalse(self.security.setup_required())
        self.security.path.unlink()
        self.assertNotEqual(key, self.security.prepare())
        self.assertEqual(self.manager.authenticate('a'), 1)

    def test_interrupted_setup_fails_closed(self):
        self.security.prepare()
        token = self.security.local_setup_token()
        with patch.object(self.manager, '_save', side_effect=OSError('simulated failure')):
            with self.assertRaises(OSError):
                self.security.complete_setup(token, 'a')
        self.assertFalse(self.manager.path.exists())
        with self.assertRaises(AccountStateError):
            self.security.prepare()
        with self.assertRaises(AccountStateError):
            self.security.complete_setup(token, None)

    def test_concurrent_setup(self):
        self.security.prepare()
        token = self.security.local_setup_token()
        def attempt(_):
            sec = AdminWebSecurity(AdminAccountManager(str(self.manager.path)))
            try:
                sec.complete_setup(token, None)
                return True
            except AccountStateError:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(8))), 1)

    def test_cross_process_reset(self):
        self.manager.initialize('before')
        ctx = multiprocessing.get_context('spawn')
        workers = [ctx.Process(target=reset_worker, args=(str(self.manager.path), p))
                   for p in ('after1', 'after2')]
        try:
            for worker in workers:
                worker.start()
            for worker in workers:
                worker.join(20)
                self.assertEqual(worker.exitcode, 0)
            self.assertEqual(self.manager.get_status()['auth_revision'], 3)
            self.assertIsNone(self.manager.authenticate('before'))
            self.assertEqual(sum(self.manager.authenticate(p) == 3 for p in ('after1', 'after2')), 1)
        finally:
            for worker in workers:
                if worker.is_alive():
                    worker.terminate()
                    worker.join()


if __name__ == '__main__':
    unittest.main(verbosity=2)
