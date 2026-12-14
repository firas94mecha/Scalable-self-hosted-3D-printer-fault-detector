# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Opt-in ROS process regression, using loopback, empty registry and test credentials.

Run after building the changed ROS package, in its sourced Python environment.
Stop normal monitoring first. No production config or device tokens are read.
"""

import contextlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.error import URLError
from urllib.request import build_opener, ProxyHandler


@contextlib.contextmanager
def receiver_process(port, credentials):
    env = os.environ.copy()
    env.update(ROS_DOMAIN_ID="87", ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST")
    command = [sys.executable, "-m", "fault_detector_nodes.http_receiver",
               "--ros-args", "-p", "host:=127.0.0.1", "-p", f"port:={port}",
               "-p", f"device_credentials_file:={credentials}"]
    # A temporary output file avoids a child process blocking on a full pipe.
    with tempfile.TemporaryFile(mode="w+b") as output:
        process = subprocess.Popen(command, env=env, stdout=output, stderr=subprocess.STDOUT)
        try:
            yield process, output
        finally:
            if process.poll() is None:
                process.send_signal(signal.SIGINT)
                try:
                    process.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            output.seek(0)
            print("\n=== Receiver output ===", flush=True)
            print(output.read().decode("utf-8", errors="replace"), flush=True)


class TestReceiverProcess(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="fd-receiver-lifecycle-")
        self.addCleanup(directory.cleanup)
        self.credentials = Path(directory.name) / "credentials.json"
        self.credentials.write_text('{"schema_version":1,"devices":{}}', encoding="utf-8")
        self.credentials.chmod(0o600)
        self.opener = build_opener(ProxyHandler({}))

    def test_bind_failure_exits(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen(1)
            port = listener.getsockname()[1]
            with receiver_process(port, self.credentials) as (process, output):
                try:
                    status = process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    self.fail("Receiver still running after bind failure")
                self.assertNotEqual(status, 0)
                output.seek(0)
                log = output.read().decode("utf-8", errors="replace")
                self.assertIn("Address already in use", log)
                self.assertIn("HTTP receiver failed", log)
            self.assertEqual(listener.getsockname()[1], port)

    def wait_ready(self, process, port):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if process.poll() is not None:
                self.fail(f"Receiver exited before readiness: {process.returncode}")
            try:
                with self.opener.open(f"http://127.0.0.1:{port}/health", timeout=1) as response:
                    self.assertEqual(json.load(response), {
                        "component": "fault-detector-receiver", "status": "ok"})
                    return
            except (OSError, URLError):
                time.sleep(0.1)
        self.fail("Receiver did not become ready")

    def test_normal_shutdown_and_restart(self):
        with socket.socket() as reservation:
            reservation.bind(("127.0.0.1", 0))
            port = reservation.getsockname()[1]
        for attempt in range(2):
            with self.subTest(attempt=attempt):
                with receiver_process(port, self.credentials) as (process, _):
                    self.wait_ready(process, port)
                    process.send_signal(signal.SIGINT)
                    self.assertEqual(process.wait(timeout=12), 0)
                with socket.socket() as probe:
                    probe.settimeout(1)
                    self.assertNotEqual(probe.connect_ex(("127.0.0.1", port)), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
