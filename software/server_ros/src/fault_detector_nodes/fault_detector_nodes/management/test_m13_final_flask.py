# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Final actual-template and Telegram route regression; no network or hardware."""
import unittest
from unittest.mock import Mock, patch
from test_admin_flask import AdminFlaskTests
from web_ui_manager import UIManager


class FinalFlaskTests(unittest.TestCase):
    setUp = AdminFlaskTests.setUp
    csrf = staticmethod(AdminFlaskTests.csrf)
    post = AdminFlaskTests.post
    setup_data = AdminFlaskTests.setup_data
    configure = AdminFlaskTests.configure
    login = AdminFlaskTests.login

    @staticmethod
    def make_ui():
        ui = UIManager()
        ui.app.testing = True
        return ui  # deliberately use real Jinja loader, not DictLoader

    def test_real_templates(self):
        self.assertEqual(self.client.get('/setup').status_code, 200)
        self.configure('template-test-password')
        self.assertEqual(self.client.get('/login').status_code, 200)
        self.login(self.client, 'template-test-password')
        for path in ('/dashboard', '/configuration', '/account', '/system', '/wizard', '/provisioning'):
            with self.subTest(path=path):
                result = self.client.get(path)
                self.assertEqual(result.status_code, 200)
                self.assertIn(b'main-content', result.data)
        for path in ('css/unified-v2-common.css', 'js/dashboard.js', 'js/configuration-v6.js',
                     'js/quick-wizard.js', 'js/provisioning-v3.js', 'js/printer-port-picker-v2.js'):
            with self.subTest(asset=path):
                response = self.client.get('/static/' + path)
                self.assertEqual(response.status_code, 200)
                response.close()

    def test_telegram_save_status_and_test_without_network(self):
        path = '/api/v1/telegram/credentials'
        test_path = '/api/v1/telegram/test'
        self.configure('telegram-test-password')
        self.assertEqual(self.client.get(path).status_code, 401)
        self.login(self.client, 'telegram-test-password')
        self.assertEqual(self.client.get(path).json, {'configured': False})
        self.assertEqual(self.client.post(test_path, headers=self.csrf(self.client)).status_code, 409)
        dummy = {'bot_token': '123:dummy-test-token', 'chat_id': '12345'}
        self.assertEqual(self.client.patch(path, json=dummy).status_code, 403)
        with patch('web_ui_manager.requests.post') as send:
            response = self.client.patch(path, json=dummy, headers=self.csrf(self.client))
            self.assertEqual(response.status_code, 200, response.json)
            self.assertTrue(response.json['restart_required'])
            self.assertEqual(self.client.get(path).json, {'configured': True})
            self.assertNotIn(dummy['bot_token'], response.get_data(as_text=True))
            unchanged = self.client.patch(path, json={'bot_token': '', 'chat_id': dummy['chat_id']}, headers=self.csrf(self.client))
            self.assertEqual(unchanged.status_code, 200)
            self.assertFalse(unchanged.json['restart_required'])
            send.assert_not_called()
            send.return_value = Mock(status_code=200)
            send.return_value.json.return_value = {'ok': True}
            result = self.client.post(test_path, headers=self.csrf(self.client))
            self.assertEqual(result.status_code, 200, result.json)
            self.assertEqual(send.call_args.kwargs['json']['chat_id'], dummy['chat_id'])
            self.assertNotIn(dummy['bot_token'], result.get_data(as_text=True))
            send.return_value.json.return_value = {'ok': False}
            self.assertEqual(self.client.post(test_path, headers=self.csrf(self.client)).status_code, 502)


if __name__ == '__main__':
    unittest.main(verbosity=2)
