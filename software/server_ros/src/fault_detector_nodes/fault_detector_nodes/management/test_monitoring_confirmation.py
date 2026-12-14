# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Exercise actual route and adapter methods with fake request/ROS transports.
No Flask server or ROS graph is needed. Full integration is a separate test.
"""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parent


def load_function(filename, name, namespace):
    tree = ast.parse((ROOT / filename).read_text())
    funcs = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name]
    assert len(funcs) == 1
    func = funcs[0]
    func.decorator_list = []  # Test the route body, not the Flask authentication wrapper.
    exec(compile(ast.Module(body=[func], type_ignores=[]), filename, 'exec'), namespace)
    return namespace[name]


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.request = Mock()
        self.request.get_data.return_value = b''
        self.adapter = Mock()
        self.adapter.start_monitoring.return_value = SimpleNamespace(success=True, message='started')
        self.ui = SimpleNamespace(runtime_config={'monitors': {'monitor01': {}}}, ros_adapter=self.adapter)
        self.route = load_function('web_ui_manager.py', 'start_monitoring', {'self': self.ui, 'request': self.request})

    def test_normal_bodyless(self):
        self.assertEqual(self.route('monitor01')[1], 200)
        self.adapter.start_monitoring.assert_called_once_with('monitor01')

    def test_explicit_boolean_true(self):
        self.request.get_data.return_value = b'json'
        self.request.get_json.return_value = {'allow_without_printer_control': True}
        self.assertEqual(self.route('monitor01')[1], 200)
        self.adapter.start_monitoring.assert_called_once_with('monitor01', allow_without_printer_control=True)

    def test_false_does_not_override(self):
        self.request.get_data.return_value = b'json'
        self.request.get_json.return_value = {'allow_without_printer_control': False}
        self.assertEqual(self.route('monitor01')[1], 200)
        self.adapter.start_monitoring.assert_called_once_with('monitor01')

    def test_malformed_confirmation_rejected(self):
        self.request.get_data.return_value = b'json'
        for payload in [None, [], {}, {'allow_without_printer_control': 'true'},
                        {'allow_without_printer_control': 1},
                        {'allow_without_printer_control': True, 'extra': True}]:
            with self.subTest(payload=payload):
                self.request.get_json.return_value = payload
                self.assertEqual(self.route('monitor01')[1], 400)
        self.adapter.start_monitoring.assert_not_called()

    def test_normal_rejection_propagated(self):
        self.adapter.start_monitoring.return_value = SimpleNamespace(success=False, message='Printer control unavailable; confirm monitoring without printer control')
        body, status = self.route('monitor01')
        self.assertEqual(status, 409)
        self.assertIn('confirm monitoring', body['message'])
        self.adapter.start_monitoring.assert_called_once_with('monitor01')

    def test_missing_runtime_rejected(self):
        self.ui.runtime_config = None
        self.assertEqual(self.route('monitor01')[1], 503)
        self.adapter.start_monitoring.assert_not_called()


class AdapterTests(unittest.TestCase):
    def test_separate_service_selection(self):
        trigger = SimpleNamespace(Request=object)
        start = load_function('dashboard_ros_adapter.py', 'start_monitoring', {'Trigger': trigger})
        normal, confirmed = Mock(), Mock()
        adapter = SimpleNamespace(monitoring_start_clients={'monitor01': normal},
                                  monitoring_start_confirmed_clients={'monitor01': confirmed},
                                  wait_for_response=Mock())
        start(adapter, 'monitor01')
        normal.call_async.assert_called_once()
        confirmed.call_async.assert_not_called()
        start(adapter, 'monitor01', allow_without_printer_control=True)
        confirmed.call_async.assert_called_once()
        normal.call_async.assert_called_once()
        with self.assertRaises(KeyError):
            start(adapter, 'other_monitor', allow_without_printer_control=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
