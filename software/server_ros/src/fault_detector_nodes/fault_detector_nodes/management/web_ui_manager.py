from flask import Flask, request, session
import os
from werkzeug.security import check_password_hash
from functools import wraps
import sys
import secrets
from config_manager import ConfigManager
import re
import threading


def require_login(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in", False):
            return {"error": "Unauthorized"}, 401
        return func(*args, **kwargs)

    return wrapper


def require_csrf(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        expected_token = session.get("csrf_token")
        received_token = request.headers.get("X-CSRF-Token")
        if expected_token is None or len(expected_token) == 0:
            return {"status": "Invalid session token"}, 403
        if received_token is None or len(received_token) == 0:
            return {"status": "Invalid request token"}, 403

        if not secrets.compare_digest(expected_token, received_token):
            return {"status": "Session token and request token don't match"}, 403

        return func(*args, **kwargs)

    return wrapper


class UIManager:
    def __init__(self):
        self.app = Flask(__name__)
        self.app.config.update({"SESSION_COOKIE_HTTPONLY": True})
        self.app.config.update({"SESSION_COOKIE_SAMESITE": "Lax"})
        self.app.config.update({"SESSION_COOKIE_SECURE": False})
        self.password_hash = os.environ.get("FAULT_DETECTOR_ADMIN_PASSWORD_HASH")
        self.app.secret_key = os.environ.get("FAULT_DETECTOR_WEB_SECRET_KEY")
        self.config_yaml_path = os.environ.get("FAULT_DETECTOR_CONFIG_FILE")
        if self.password_hash is None or len(self.password_hash) == 0:
            raise RuntimeError("missing password hash")
        if self.app.secret_key is None or len(self.app.secret_key) == 0:
            raise RuntimeError("missing secret key")
        if self.config_yaml_path is None or len(self.config_yaml_path) == 0:
            raise RuntimeError("Missing config.yaml")

        self.config_manager = ConfigManager(self.config_yaml_path)
        self.config = {}

        self.config_lock = threading.Lock()

        @self.app.get("/health")
        def get_health():
            return {"status": "ok"}

        @self.app.get("/login")
        def get_login():
            return {"status": "ok"}, 200

        @self.app.post("/login")
        @require_csrf
        def login():
            json_password = request.get_json(silent=True)
            if not isinstance(json_password, dict):
                return {"status": "Json is not dictionary"}, 400
            if "password" not in json_password:
                return {"status": "Json is missing password field"}, 400
            user_password = json_password["password"]
            if type(user_password) is not str:
                return {"status": "Password is not string"}, 400
            if len(user_password) == 0:
                return {"status": "Password is empty"}, 400

            is_valid = check_password_hash(self.password_hash, user_password)

            if not is_valid:
                print("Incorrect password")
                return {"status": "Incorrect password"}, 401

            session["admin_logged_in"] = True
            return {"status": "Admin logged in successfuly"}, 200

        @self.app.get("/session")
        def get_session():
            return {"authenticated": session.get("admin_logged_in", False)}, 200

        @self.app.post("/logout")
        @require_login
        @require_csrf
        def logout():
            session.clear()
            return {"status": "ok"}, 200

        @self.app.get("/csrf-token")
        def get_csrf_token():
            if "csrf_token" not in session:
                session["csrf_token"] = secrets.token_urlsafe(32)
            return {"csrf_token": session["csrf_token"]}, 200

        @self.app.get("/api/v1/config")
        @require_login
        def get_configuration():
            self.config = self.config_manager.load()
            return {"config": self.config}, 200

        @self.app.post("/api/v1/devices")
        @require_login
        @require_csrf
        def register_device():
            device_json = request.get_json(silent=True)
            if not isinstance(device_json, dict):
                return {"error": "Request body must be a JSON object"}, 400
            if "device_id" not in device_json:
                return {"error": "Request body must have a device ID"}, 400

            device_id = device_json["device_id"]
            with self.config_lock:
                try:
                    config = self.config_manager.register_device(device_id)
                except ValueError as exc:
                    if str(exc) == "Device already registered":
                        return {"error": "Device already registered"}, 409
                    return {"error": str(exc)}, 400

            return {
                    "status": "created",
                    "device_id": device_id,
                    "monitor_id": config["devices"][device_id]["monitor_id"],
                    "restart_required": True
                    }, 201

        @self.app.patch("/api/v1/monitors/<monitor_id>/printer")
        @require_login
        @require_csrf
        def associate_printer(monitor_id):
            device_json = request.get_json(silent=True)

            if not isinstance(device_json, dict):
                return {"error": "Request body must be a JSON object"}, 400

            if "printer_id" not in device_json:
                return {"error": "Request body must have a printer ID"}, 400

            printer_id = device_json["printer_id"]

            with self.config_lock:
                try:
                    changed = self.config_manager.associate_printer(
                        monitor_id, printer_id
                    )
                except KeyError as exc:
                    return {"error": str(exc.args[0])}, 404
                except ValueError as exc:
                    if str(exc) == "Printer already associated with another monitor":
                        return {"error": str(exc)}, 409
                    return {"error": str(exc)}, 400

            return {
                "status": "updated" if changed else "unchanged",
                "monitor_id": monitor_id,
                "printer_id": printer_id,
                "restart_required": changed
            }, 200

        @self.app.post("/api/v1/printers")
        @require_login
        @require_csrf
        def register_printer():
            printer_json = request.get_json(silent=True)

            if not isinstance(printer_json, dict):
                return {"error": "Request body must be a JSON object"}, 400

            if "printer_id" not in printer_json:
                return {"error": "Missing printer_id"}, 400

            printer_id = printer_json["printer_id"]

            # All remaining fields form the printer configuration
            printer_config = {
                key: value
                for key, value in printer_json.items()
                if key != "printer_id"
            }

            with self.config_lock:
                try:
                    self.config_manager.register_printer(
                        printer_id, printer_config
                    )
                except ValueError as exc:
                    if str(exc) == "Printer already registered":
                        return {"error": str(exc)}, 409

                    return {"error": str(exc)}, 400

                except TypeError as exc:
                    return {"error": str(exc)}, 400

            return {
                "status": "created",
                "printer_id": printer_id,
                "restart_required": True
            }, 201

        @self.app.patch("/api/v1/monitors/<monitor_id>/alarms")
        @require_login
        @require_csrf
        def update_monitor_alarms(monitor_id):
            updates = request.get_json(silent=True)

            if not isinstance(updates, dict):
                return {"error": "Request body must be a JSON object"}, 400

            if not updates:
                return {"error": "At least one alarm setting is required"}, 400

            with self.config_lock:
                try:
                    changed = self.config_manager.update_monitor_alarms(
                        monitor_id, updates
                    )

                except KeyError as exc:
                    return {"error": str(exc.args[0])}, 404

                except (ValueError, TypeError) as exc:
                    return {"error": str(exc)}, 400

            return {
                "status": "updated" if changed else "unchanged",
                "monitor_id": monitor_id,
                "restart_required": changed
            }, 200

        @self.app.patch("/api/v1/monitors/<monitor_id>/detection")
        @require_login
        @require_csrf
        def update_monitor_detection(monitor_id):
            updates = request.get_json(silent=True)

            if not isinstance(updates, dict):
                return {"error": "Request body must be a JSON object"}, 400

            if not updates:
                return {"error": "At least one detection setting is required"}, 400

            with self.config_lock:
                try:
                    changed = self.config_manager.update_monitor_detection(
                        monitor_id,
                        updates
                    )

                except KeyError as exc:
                    return {"error": str(exc.args[0])}, 404

                except (ValueError, TypeError) as exc:
                    return {"error": str(exc)}, 400

            return {
                "status": "updated" if changed else "unchanged",
                "monitor_id": monitor_id,
                "restart_required": changed
            }, 200


if __name__ == "__main__":
    web_ui_manager = UIManager()
    if "--test" in sys.argv:
        from getpass import getpass

        client = web_ui_manager.app.test_client()

        token = client.get("/csrf-token").json["csrf_token"]
        csrf_headers = {"X-CSRF-Token": token}
        response = client.post("/login",
                               json={"password": getpass("Admin password: ")},
                               headers=csrf_headers)
        assert response.status_code == 200

        from tempfile import TemporaryDirectory
        from pathlib import Path

        with TemporaryDirectory() as temp_dir:

            test_manager = ConfigManager(Path(temp_dir) / "config.yaml")

            # Create an empty configuration
            test_manager.save({
                "schema_version": 2,
                "server": {
                    "receiver": {
                        "host": "127.0.0.1",
                        "port": 8080
                    }
                },
                "devices": {},
                "monitors": {},
                "printers": {}
            })

            # Automatically create monitor01
            test_manager.register_device("device01")

            original_manager = web_ui_manager.config_manager
            web_ui_manager.config_manager = test_manager

            try:
                def update_detection(
                    updates,
                    monitor_id="monitor01",
                    headers=csrf_headers
                ):
                    return client.patch(
                        f"/api/v1/monitors/{monitor_id}/detection",
                        json=updates,
                        headers=headers
                    )

                # ----------------------------------------
                # 1. Update spaghetti confidence
                # ----------------------------------------

                response = update_detection({
                    "spaghetti": {
                        "critical_spaghetti_confidence": 0.9
                    }
                })

                assert response.status_code == 200, response.json
                assert response.json["status"] == "updated"
                assert response.json["restart_required"] is True

                config = test_manager.load()
                detection = config["monitors"]["monitor01"]["detection"]

                assert detection["spaghetti"]["critical_spaghetti_confidence"] == 0.9

                # Unspecified settings must remain unchanged
                assert detection["spaghetti"]["spaghetti_frame_buffer_size"] == 5
                assert detection["spaghetti"]["critical_spaghetti_count"] == 3
                assert detection["filament"]["filament_motion_timeout_ms"] == 15000

                # ----------------------------------------
                # 2. Update filament timeout
                # ----------------------------------------

                response = update_detection({
                    "filament": {
                        "filament_motion_timeout_ms": 30000
                    }
                })

                assert response.status_code == 200, response.json

                config = test_manager.load()

                assert (
                    config["monitors"]["monitor01"]["detection"]
                    ["filament"]["filament_motion_timeout_ms"]
                    == 30000
                )

                # ----------------------------------------
                # 3. Update multiple settings together
                # ----------------------------------------

                response = update_detection({
                    "spaghetti": {
                        "spaghetti_frame_buffer_size": 8,
                        "critical_spaghetti_count": 6
                    },
                    "filament": {
                        "filament_motion_timeout_ms": 20000
                    }
                })

                assert response.status_code == 200, response.json
                assert response.json["status"] == "updated"

                config = test_manager.load()
                detection = config["monitors"]["monitor01"]["detection"]

                assert detection["spaghetti"]["spaghetti_frame_buffer_size"] == 8
                assert detection["spaghetti"]["critical_spaghetti_count"] == 6
                assert detection["filament"]["filament_motion_timeout_ms"] == 20000

                # ----------------------------------------
                # 4. Repeat identical settings
                # ----------------------------------------

                response = update_detection({
                    "spaghetti": {
                        "critical_spaghetti_confidence": 0.9
                    }
                })

                assert response.status_code == 200, response.json
                assert response.json["status"] == "unchanged"
                assert response.json["restart_required"] is False

                # Save current valid state for comparison
                valid_config = test_manager.load()

                # ----------------------------------------
                # 5. Unknown monitor
                # ----------------------------------------

                response = update_detection(
                    {"filament": {"filament_motion_timeout_ms": 10000}},
                    monitor_id="monitor99"
                )

                assert response.status_code == 404, response.json

                # ----------------------------------------
                # 6. Invalid monitor ID
                # ----------------------------------------

                response = update_detection(
                    {"filament": {"filament_motion_timeout_ms": 10000}},
                    monitor_id="invalid-monitor"
                )

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 7. Unknown detection section
                # ----------------------------------------

                response = update_detection({
                    "temperature": {
                        "threshold": 200
                    }
                })

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 8. Unknown spaghetti parameter
                # ----------------------------------------

                response = update_detection({
                    "spaghetti": {
                        "unknown_setting": 123
                    }
                })

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 9. Invalid confidence values
                # ----------------------------------------

                for value in [-0.1, 0, 1.5, "high", True, None]:
                    response = update_detection({
                        "spaghetti": {
                            "critical_spaghetti_confidence": value
                        }
                    })

                    assert response.status_code == 400, (
                        value, response.json
                    )

                # ----------------------------------------
                # 10. Invalid buffer size
                # ----------------------------------------

                for value in [0, -1, 2.5, "five", True, None]:
                    response = update_detection({
                        "spaghetti": {
                            "spaghetti_frame_buffer_size": value
                        }
                    })

                    assert response.status_code == 400, (
                        value, response.json
                    )

                # ----------------------------------------
                # 11. Critical count exceeds buffer
                # ----------------------------------------

                # Current buffer size is 8
                response = update_detection({
                    "spaghetti": {
                        "critical_spaghetti_count": 9
                    }
                })

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 12. Reducing buffer below critical count
                # ----------------------------------------

                # Current critical count is 6
                response = update_detection({
                    "spaghetti": {
                        "spaghetti_frame_buffer_size": 4
                    }
                })

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 13. Invalid filament timeout
                # ----------------------------------------

                for value in [0, -100, 1.5, "30000", True, None]:
                    response = update_detection({
                        "filament": {
                            "filament_motion_timeout_ms": value
                        }
                    })

                    assert response.status_code == 400, (
                        value, response.json
                    )

                # ----------------------------------------
                # 14. Empty request
                # ----------------------------------------

                response = update_detection({})

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 15. Empty detection section
                # ----------------------------------------

                response = update_detection({
                    "spaghetti": {}
                })

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 16. Invalid nested structure
                # ----------------------------------------

                response = update_detection({
                    "spaghetti": "invalid"
                })

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 17. Invalid JSON structure
                # ----------------------------------------

                response = update_detection([
                    "spaghetti",
                    "filament"
                ])

                assert response.status_code == 400, response.json

                # ----------------------------------------
                # 18. Verify failed requests changed nothing
                # ----------------------------------------

                config = test_manager.load()

                assert config == valid_config

                # ----------------------------------------
                # 19. Missing CSRF token
                # ----------------------------------------

                response = update_detection(
                    {"filament": {"filament_motion_timeout_ms": 10000}},
                    headers={}
                )

                assert response.status_code == 403, response.json

                # ----------------------------------------
                # 20. Unauthenticated request
                # ----------------------------------------

                other_client = web_ui_manager.app.test_client()

                response = other_client.patch(
                    "/api/v1/monitors/monitor01/detection",
                    json={
                        "filament": {
                            "filament_motion_timeout_ms": 10000
                        }
                    }
                )

                assert response.status_code == 401, response.json

                # ----------------------------------------
                # 21. Restore original detection defaults
                # ----------------------------------------

                response = update_detection({
                    "spaghetti": {
                        "critical_spaghetti_confidence": 0.8,
                        "spaghetti_frame_buffer_size": 5,
                        "critical_spaghetti_count": 3
                    },
                    "filament": {
                        "filament_motion_timeout_ms": 15000
                    }
                })

                assert response.status_code == 200, response.json

                config = test_manager.load()
                detection = config["monitors"]["monitor01"]["detection"]

                assert detection == {
                    "spaghetti": {
                        "critical_spaghetti_confidence": 0.8,
                        "spaghetti_frame_buffer_size": 5,
                        "critical_spaghetti_count": 3
                    },
                    "filament": {
                        "filament_motion_timeout_ms": 15000
                    }
                }

                print("All detection configuration tests passed!")

            finally:
                web_ui_manager.config_manager = original_manager
    else:
        web_ui_manager.app.run(
            host="127.0.0.1",
            port=5000
        )
