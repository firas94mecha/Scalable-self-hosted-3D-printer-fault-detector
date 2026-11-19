"""Windows-only, ROS-free test harness for M13 equipment removal.

Place this file next to web_ui_manager.py, config_manager.py,
secrets_manager.py, and device_credential_manager.py.

Usage:
  py test_windows_removal_ui.py --self-test
  py test_windows_removal_ui.py --ros-active
  py test_windows_removal_ui.py --ros-stopped

All changes occur in a disposable temporary directory. This deliberately does
not run rclpy, contact a physical printer, or read production configuration.
Never use this mock adapter in a production or publicly exposed Web UI.
"""

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from werkzeug.security import generate_password_hash


TEST_PASSWORD = "WindowsTestOnly-2026!"
TEST_DEVICE_1 = "windows-device-01"
TEST_DEVICE_2 = "windows-device-02"
TEST_PRINTER_1 = "windows-printer-01"
TEST_PRINTER_2 = "windows-printer-02"
TEST_PRINTER_3 = "windows-printer-03"


class FakeROSGraph:
    """Only simulates the method used by the offline-deletion safety guard."""

    def __init__(self, active=False):
        self.active = active

    def get_node_names_and_namespaces(self):
        if self.active:
            return [
                ("http_receiver", "/"),
                ("fault_manager", "/monitor01"),
            ]
        return []


def prepare_app(directory: Path, active: bool):
    """Initialize the real Flask UI using exclusively temporary paths."""
    config_path = directory / "config.yaml"
    secrets_path = directory / "secrets.yaml"  # Intentionally absent.
    credentials_path = directory / "device_credentials.json"

    # Override environment variables for THIS test process only.
    os.environ["FAULT_DETECTOR_CONFIG_FILE"] = str(config_path)
    os.environ["FAULT_DETECTOR_SECRETS_FILE"] = str(secrets_path)
    os.environ["FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE"] = str(credentials_path)
    os.environ["FAULT_DETECTOR_ADMIN_PASSWORD_HASH"] = generate_password_hash(
        TEST_PASSWORD
    )
    os.environ["FAULT_DETECTOR_WEB_SECRET_KEY"] = "temporary-windows-ui-test-secret"

    # Imports are deliberately below the environment setup. Importing the
    # module does NOT run its __main__ block (which normally imports rclpy).
    from config_manager import ConfigManager
    from web_ui_manager import UIManager

    config_manager = ConfigManager(str(config_path))
    config_manager.save(
        {
            "schema_version": 2,
            "server": {"receiver": {"host": "127.0.0.1", "port": 8080}},
            "devices": {},
            "monitors": {},
            "printers": {},
        }
    )

    config_manager.register_device(TEST_DEVICE_1)
    config_manager.register_device(TEST_DEVICE_2)
    config_manager.register_printer(TEST_PRINTER_1, {"backend": "mock"})
    config_manager.register_printer(TEST_PRINTER_2, {"backend": "mock"})
    config_manager.register_printer(TEST_PRINTER_3, {"backend": "mock"})

    seeded = config_manager.load()
    monitor_1 = seeded["devices"][TEST_DEVICE_1]["monitor_id"]
    monitor_2 = seeded["devices"][TEST_DEVICE_2]["monitor_id"]
    config_manager.associate_printer(monitor_1, TEST_PRINTER_1)
    config_manager.associate_printer(monitor_2, TEST_PRINTER_3)

    ui = UIManager()
    mock_ros = FakeROSGraph(active=active)
    ui.ros_adapter = mock_ros
    return ui, mock_ros, config_manager, monitor_1, monitor_2, credentials_path


def self_test(ui, ros, manager, monitor_1, monitor_2):
    client = ui.app.test_client()
    headers = {"X-CSRF-Token": "windows-test-csrf"}

    # No authentication: operations must fail.
    response = client.delete(f"/api/v1/devices/{TEST_DEVICE_2}",
                             headers=headers, json={})
    assert response.status_code == 401, (response.status_code, response.json)

    with client.session_transaction() as session:
        session["admin_logged_in"] = True
        session["csrf_token"] = "windows-test-csrf"

    # Missing CSRF: operations must fail.
    response = client.delete(f"/api/v1/devices/{TEST_DEVICE_2}", json={})
    assert response.status_code == 403, (response.status_code, response.json)

    # Simulate active ROS: deletion must be blocked.
    ros.active = True
    response = client.delete(f"/api/v1/devices/{TEST_DEVICE_2}",
                             headers=headers, json={})
    assert response.status_code == 409, (response.status_code, response.json)
    assert TEST_DEVICE_2 in manager.load()["devices"]
    print("PASS: active monitoring blocks device deletion (409)")

    # Simulate stopped ROS: associated printer still cannot be deleted.
    ros.active = False
    response = client.delete(f"/api/v1/printers/{TEST_PRINTER_1}",
                             headers=headers, json={})
    assert response.status_code == 409, (response.status_code, response.json)
    print("PASS: associated printer cannot be deleted (409)")

    # Detach printer via your EXISTING endpoint.
    response = client.patch(f"/api/v1/monitors/{monitor_1}/printer",
                            headers=headers, json={"printer_id": None})
    assert response.status_code == 200, (response.status_code, response.json)
    print("PASS: printer can be detached (200)")

    response = client.delete(f"/api/v1/printers/{TEST_PRINTER_1}",
                             headers=headers, json={})
    assert response.status_code == 200, (response.status_code, response.json)
    print("PASS: detached printer can be deleted (200)")

    # Issue a fake credential so we can verify deletion revokes it.
    ui.device_credential_manager.issue_token(TEST_DEVICE_2)
    response = client.delete(f"/api/v1/devices/{TEST_DEVICE_2}",
                             headers=headers, json={})
    assert response.status_code == 200, (response.status_code, response.json)
    print("PASS: offline device deletion succeeds (200)")

    config = manager.load()
    assert TEST_DEVICE_2 not in config["devices"]
    assert monitor_2 not in config["monitors"]
    assert TEST_DEVICE_1 in config["devices"]
    assert monitor_1 in config["monitors"]
    assert TEST_PRINTER_3 in config["printers"]  # Physical printer kept.
    assert TEST_PRINTER_2 in config["printers"]  # Unrelated printer kept.
    assert TEST_PRINTER_1 not in config["printers"]
    assert ui.device_credential_manager.credential_status(TEST_DEVICE_2)["revoked"]
    print("PASS: device/monitor removed; printers preserved; token revoked")

    response = client.delete("/api/v1/devices/not-registered",
                             headers=headers, json={})
    assert response.status_code == 404, (response.status_code, response.json)
    print("PASS: unknown device rejected (404)")

    # Reloading YAML verifies the changes were persisted.
    assert manager.load() == config
    print("PASS: deletion persists on disk")
    print("\nALL WINDOWS REMOVAL TESTS PASSED (without ROS 2).")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--self-test", action="store_true",
                       help="Run automated Flask/API tests")
    group.add_argument("--ros-active", action="store_true",
                       help="Browser UI, fake ROS monitoring ACTIVE")
    group.add_argument("--ros-stopped", action="store_true",
                       help="Browser UI, fake ROS monitoring STOPPED")
    args = parser.parse_args()

    with TemporaryDirectory(prefix="fault-detector-win-test-") as temp:
        ui, ros, manager, m1, m2, credentials = prepare_app(
            Path(temp), active=args.ros_active
        )
        print("\nTEST-ONLY environment; nothing touches live config or printers.")
        print("Temporary data:", temp)

        if args.self_test:
            self_test(ui, ros, manager, m1, m2)
            return

        print("Mock ROS state:", "ACTIVE" if ros.active else "STOPPED")
        print("Web UI address: http://127.0.0.1:5000/configuration")
        print("Test admin password:", TEST_PASSWORD)
        print("Use Ctrl+C to stop. Temporary data will then be discarded.\n")
        ui.app.run(host="127.0.0.1", port=5000,
                   debug=False, use_reloader=False)


if __name__ == "__main__":
    main()
