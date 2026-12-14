# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""ROS-independent supervision tests, plus real Waitress socket regressions."""

import importlib.util
import socket
import threading
import time
import unittest
from unittest.mock import patch
from urllib.request import build_opener, ProxyHandler

from fault_detector_nodes import http_server_lifecycle as lifecycle


class TestSupervision(unittest.TestCase):
    def test_bind_error_prevents_ros_spin(self):
        def spin(_timeout):
            self.fail("ROS must not spin if the HTTP server cannot bind")
        with patch.object(lifecycle, "_open_waitress", side_effect=OSError("bind failure")):
            with self.assertRaisesRegex(OSError, "bind failure"):
                lifecycle.run_supervised_http(None, "127.0.0.1", 12345,
                    spin_once=spin, is_running=lambda: True)

    def test_http_failure_propagates_and_closes(self):
        closed = []
        def run(_stop):
            raise OSError("I/O failed")
        with patch.object(lifecycle, "_open_waitress", return_value=(run, lambda: closed.append(True))):
            with self.assertRaisesRegex(RuntimeError, "HTTP receiver") as error:
                lifecycle.run_supervised_http(None, "127.0.0.1", 12345,
                    spin_once=lambda _: time.sleep(0.01), is_running=lambda: True)
        self.assertIsInstance(error.exception.__cause__, OSError)
        self.assertEqual(closed, [True])

    def test_unexpected_return_is_fatal(self):
        with patch.object(lifecycle, "_open_waitress", return_value=(lambda _: None, lambda: None)):
            with self.assertRaisesRegex(RuntimeError, "HTTP receiver"):
                lifecycle.run_supervised_http(None, "127.0.0.1", 12345,
                    spin_once=lambda _: time.sleep(0.01), is_running=lambda: True)

    def test_normal_shutdown_joins_before_close(self):
        events = []
        running = threading.Event()
        running.set()
        started = threading.Event()
        def run(stop):
            started.set()
            stop.wait()
            events.append("io stopped")
        def spin(_timeout):
            self.assertTrue(started.wait(1))
            running.clear()
        with patch.object(lifecycle, "_open_waitress", return_value=(run, lambda: events.append("closed"))):
            lifecycle.run_supervised_http(None, "127.0.0.1", 12345,
                spin_once=spin, is_running=running.is_set)
        self.assertEqual(events, ["io stopped", "closed"])

    def test_ros_interrupt_closes_http(self):
        closed = []
        def spin(_timeout):
            raise KeyboardInterrupt
        with patch.object(lifecycle, "_open_waitress", return_value=(lambda stop: stop.wait(), lambda: closed.append(True))):
            with self.assertRaises(KeyboardInterrupt):
                lifecycle.run_supervised_http(None, "127.0.0.1", 12345,
                    spin_once=spin, is_running=lambda: True)
        self.assertEqual(closed, [True])

    def test_ros_callback_error_is_not_swallowed(self):
        closed = []
        def spin(_timeout):
            raise ValueError("ROS callback failed")
        with patch.object(lifecycle, "_open_waitress", return_value=(lambda stop: stop.wait(), lambda: closed.append(True))):
            with self.assertRaisesRegex(ValueError, "ROS callback failed"):
                lifecycle.run_supervised_http(None, "127.0.0.1", 12345,
                    spin_once=spin, is_running=lambda: True)
        self.assertEqual(closed, [True])


def app(environ, start_response):
    body = b"ok"
    start_response("200 OK", [("Content-Type", "text/plain"), ("Content-Length", str(len(body)))])
    return [body]


@unittest.skipUnless(importlib.util.find_spec("waitress"), "Waitress not installed")
class TestRealWaitress(unittest.TestCase):
    def test_occupied_port_fails_without_spinning(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            with self.assertRaises(OSError):
                lifecycle.run_supervised_http(app, "127.0.0.1", listener.getsockname()[1],
                    spin_once=lambda _: self.fail("ROS spun after bind failure"),
                    is_running=lambda: True)
            self.assertTrue(listener.getsockname()[1])

    def test_real_request_and_clean_shutdown(self):
        # Reserve a temporary loopback port rather than the production port.
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        running = threading.Event()
        running.set()
        def spin(_timeout):
            opener = build_opener(ProxyHandler({}))
            with opener.open(f"http://127.0.0.1:{port}/health", timeout=3) as response:
                self.assertEqual(response.read(), b"ok")
            running.clear()
        lifecycle.run_supervised_http(app, "127.0.0.1", port,
            spin_once=spin, is_running=running.is_set)
        with socket.socket() as probe:
            probe.settimeout(1)
            self.assertNotEqual(probe.connect_ex(("127.0.0.1", port)), 0)
        # Bind again immediately (same SO_REUSEADDR behavior as Waitress).
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(("127.0.0.1", port))

    def test_io_loop_exception_is_fatal(self):
        from waitress import wasyncore
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        with patch.object(wasyncore, "loop", side_effect=OSError("simulated I/O failure")):
            with self.assertRaisesRegex(RuntimeError, "HTTP receiver") as error:
                lifecycle.run_supervised_http(app, "127.0.0.1", port,
                    spin_once=lambda _: time.sleep(0.01), is_running=lambda: True)
        self.assertIsInstance(error.exception.__cause__, OSError)


    def test_listener_loss_is_fatal(self):
        from waitress import wasyncore
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        def close_listener(*, map, **_kwargs):
            for channel in list(map.values()):
                if channel.accepting:
                    channel.close()
        with patch.object(wasyncore, "loop", side_effect=close_listener):
            with self.assertRaisesRegex(RuntimeError, "HTTP receiver") as error:
                lifecycle.run_supervised_http(app, "127.0.0.1", port,
                    spin_once=lambda _: time.sleep(0.01), is_running=lambda: True)
        self.assertIn("listening socket closed", str(error.exception.__cause__))


if __name__ == "__main__":
    unittest.main()
