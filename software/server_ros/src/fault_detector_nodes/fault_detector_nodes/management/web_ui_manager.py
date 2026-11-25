from flask import Flask, request, session, render_template, redirect, url_for, Response, make_response
import os
from werkzeug.security import check_password_hash
from functools import wraps
import sys
import secrets
from config_manager import ConfigManager
from secrets_manager import SecretsManager
import re
import threading
import time
import yaml
import requests
from pathlib import Path
from device_credential_manager import DeviceCredentialManager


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
    MAX_IMAGE_AGE_SECONDS = 15.0

    def __init__(self):
        self.app = Flask(__name__,
                         template_folder="web_ui/templates",
                         static_folder="web_ui/static")
        self.app.config.update({"SESSION_COOKIE_HTTPONLY": True})
        self.app.config.update({"SESSION_COOKIE_SAMESITE": "Lax"})
        self.app.config.update({"SESSION_COOKIE_SECURE": False})
        self.password_hash = os.environ.get("FAULT_DETECTOR_ADMIN_PASSWORD_HASH")
        self.app.secret_key = os.environ.get("FAULT_DETECTOR_WEB_SECRET_KEY")
        self.config_yaml_path = os.environ.get("FAULT_DETECTOR_CONFIG_FILE")
        # FAULT_DETECTOR_CONFIG_FILE_TEST #FAULT_DETECTOR_CONFIG_FILE
        self.secrets_yaml_path = os.environ.get("FAULT_DETECTOR_SECRETS_FILE")
        if not self.secrets_yaml_path:
            raise RuntimeError("Missing FAULT_DETECTOR_SECRETS_FILE environment variable")
        if self.password_hash is None or len(self.password_hash) == 0:
            raise RuntimeError("missing password hash")
        if self.app.secret_key is None or len(self.app.secret_key) == 0:
            raise RuntimeError("missing secret key")
        if self.config_yaml_path is None or len(self.config_yaml_path) == 0:
            raise RuntimeError("Missing config.yaml")

        self.config_manager = ConfigManager(self.config_yaml_path)
        self.config = dict()
        self.secrets_manager = SecretsManager(self.secrets_yaml_path)
        self.secrets = dict()

        credentials_file = os.environ.get("FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE")

        if not credentials_file:
            credentials_file = str(
                Path(self.config_yaml_path).parent / "device_credentials.json"
            )

        self.device_credential_manager = DeviceCredentialManager(credentials_file)

        self.config_lock = threading.Lock()
        self.secrets_lock = threading.Lock()

        self.ros_adapter = None
        self.runtime_config = None

        def monitoring_is_stopped():
            if self.ros_adapter is None:
                raise RuntimeError("ROS status is unavailable")

            monitoring_nodes = {
                "http_receiver",
                "http_receiver_node",
                "alarm_manager",
                "vision_detector",
                "filament_monitor",
                "printer_motion_detector",
                "fault_manager",
                "printer_controller"
            }

            nodes = self.ros_adapter.get_node_names_and_namespaces()

            return not any(
                name in monitoring_nodes
                for name, namespace in nodes
            )

        @self.app.get("/health")
        def get_health():
            return {
                "application": "fault-detector",
                "component": "web-ui",
                "status": "ok"
                }

        @self.app.get("/login")
        def get_login():
            return render_template("login.html")

        @self.app.get("/dashboard")
        def get_dashboard():
            if not session.get("admin_logged_in", False):
                return redirect(url_for("get_login"))

            return render_template("dashboard.html")

        @self.app.get("/configuration")
        def get_configuration_page():
            if not session.get("admin_logged_in", False):
                return redirect(url_for("get_login"))

            return render_template("configuration.html")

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

        # =========================================================
        # DEVICE CREDENTIAL MANAGEMENT
        # =========================================================

        def credentials_response(payload, code=200):
            response = make_response(payload, code)

            response.headers["Cache-Control"] = "no-store, private"
            response.headers["Pragma"] = "no-cache"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["Referrer-Policy"] = "no-referrer"

            return response

        def registered_device(device_id):
            if DeviceCredentialManager.DEVICE_ID_PATTERN.fullmatch(device_id) is None:
                return False

            config = self.config_manager.load()
            return device_id in config["devices"]

        # ---------------------------------------------------------
        # GET — Credential status
        # ---------------------------------------------------------

        @self.app.get("/api/v1/devices/<device_id>/credentials")
        @require_login
        def get_device_credential_status(device_id):
            try:
                with self.config_lock:
                    if not registered_device(device_id):
                        return credentials_response(
                            {"error": "Unknown device"}, 404
                        )

                status = self.device_credential_manager.credential_status(
                    device_id
                )

            except (OSError, ValueError, TypeError):
                self.app.logger.exception("Credential status lookup failed")

                return credentials_response(
                    {"error": "Credential store unavailable"}, 503
                )

            return credentials_response({
                "device_id": device_id,
                **status
            })

        # ---------------------------------------------------------
        # POST — Issue first token
        # ---------------------------------------------------------

        @self.app.post("/api/v1/devices/<device_id>/credentials")
        @require_login
        @require_csrf
        def issue_device_credential(device_id):
            try:
                with self.config_lock:
                    if not registered_device(device_id):
                        return credentials_response(
                            {"error": "Unknown device"}, 404
                        )

                    token = self.device_credential_manager.issue_token(
                        device_id
                    )

            except ValueError as exc:
                if str(exc) == "Device already has a credential; rotate explicitly":
                    return credentials_response(
                        {"error": "Credential already exists; rotate instead"},
                        409
                    )

                self.app.logger.exception("Credential issue failed")

                return credentials_response(
                    {"error": "Credential store unavailable"}, 503
                )

            except (OSError, TypeError):
                self.app.logger.exception("Credential issue failed")

                return credentials_response(
                    {"error": "Credential store unavailable"}, 503
                )

            return credentials_response({
                "status": "created",
                "device_id": device_id,
                "configured": True,
                "revoked": False,
                "token": token
            }, 201)

        # ---------------------------------------------------------
        # POST — Rotate token
        # ---------------------------------------------------------

        @self.app.post("/api/v1/devices/<device_id>/credentials/rotate")
        @require_login
        @require_csrf
        def rotate_device_credential(device_id):
            try:
                with self.config_lock:
                    if not registered_device(device_id):
                        return credentials_response(
                            {"error": "Unknown device"}, 404
                        )

                    token = self.device_credential_manager.rotate_token(
                        device_id
                    )

            except KeyError:
                return credentials_response(
                    {"error": "No credential to rotate"}, 404
                )

            except (OSError, ValueError, TypeError):
                self.app.logger.exception("Credential rotation failed")

                return credentials_response(
                    {"error": "Credential store unavailable"}, 503
                )

            return credentials_response({
                "status": "rotated",
                "device_id": device_id,
                "configured": True,
                "revoked": False,
                "token": token
            })

        # ---------------------------------------------------------
        # POST — Revoke token
        # ---------------------------------------------------------

        @self.app.post("/api/v1/devices/<device_id>/credentials/revoke")
        @require_login
        @require_csrf
        def revoke_device_credential(device_id):
            try:
                with self.config_lock:
                    if not registered_device(device_id):
                        return credentials_response(
                            {"error": "Unknown device"}, 404
                        )

                    changed = self.device_credential_manager.revoke_token(
                        device_id
                    )

            except KeyError:
                return credentials_response(
                    {"error": "No credential to revoke"}, 404
                )

            except (OSError, ValueError, TypeError):
                self.app.logger.exception("Credential revocation failed")

                return credentials_response(
                    {"error": "Credential store unavailable"}, 503
                )

            return credentials_response({
                "status": "revoked" if changed else "unchanged",
                "device_id": device_id,
                "configured": True,
                "revoked": True
            })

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

        @self.app.delete("/api/v1/printers/<printer_id>")
        @require_login
        @require_csrf
        def delete_printer(printer_id):
            with self.config_lock:
                try:
                    deleted = self.config_manager.delete_printer(printer_id)

                except KeyError:
                    return {
                        "error": "Unknown printer"
                    }, 404

                except ValueError as exc:
                    error_message = str(exc)

                    if "is associated with monitor(s)" in error_message:
                        return {
                            "error": "printer_in_use",
                            "message": error_message
                        }, 409

                    return {
                        "error": "invalid_printer_id",
                        "message": error_message
                    }, 400

                except (OSError, TypeError):
                    self.app.logger.exception(
                        "Failed to delete printer configuration"
                    )
                    return {
                        "error": "configuration_unavailable"
                    }, 503

            return {
                "status": "deleted",
                "printer_id": deleted["printer_id"],
                "restart_required": True
            }, 200

        @self.app.delete("/api/v1/devices/<device_id>")
        @require_login
        @require_csrf
        def delete_device(device_id):

            try:
                self.config_manager._identifier(device_id, "Device ID")
            except ValueError as exc:
                return {"error": str(exc)}, 400

            with self.config_lock:

                try:
                    config = self.config_manager.load()
                except (OSError, ValueError, TypeError):
                    self.app.logger.exception("Cannot load configuration")
                    return {"error": "Configuration unavailable"}, 503

                if device_id not in config["devices"]:
                    return {"error": "Unknown device"}, 404

                try:
                    stopped = monitoring_is_stopped()
                except Exception:
                    self.app.logger.exception("Cannot verify ROS runtime")
                    return {"error": "Cannot verify monitoring state"}, 503

                if not stopped:
                    return {
                        "error": "monitoring_active",
                        "message": "Stop ROS monitoring before deleting a device"
                    }, 409

                try:
                    credentials = (
                        self.device_credential_manager.credential_status(device_id)
                    )

                    if credentials["configured"] and not credentials["revoked"]:
                        self.device_credential_manager.revoke_token(device_id)

                    deleted = self.config_manager.delete_device(device_id)

                except (OSError, ValueError, TypeError, KeyError):
                    self.app.logger.exception("Device deletion failed")
                    return {
                        "error": "deletion_failed",
                        "message": "Deletion failed; check credential and configuration state"
                    }, 503

            return {
                "status": "deleted",
                "device_id": deleted["device_id"],
                "monitor_id": deleted["monitor_id"],
                "printer_preserved": deleted["printer_id"],
                "restart_required": True
            }, 200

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

        @self.app.get("/api/v1/devices/<device_id>/status")
        @require_login
        def get_device_status(device_id):
            config = self.config_manager.load()
            if device_id not in config["devices"]:
                return {
                    "device_id": device_id,
                    "status": f"Unknown device {device_id}"
                }, 404
            if self.ros_adapter is None:
                return {
                    "device_id": device_id,
                    "status": f"{device_id} Monitoring backend unavailable"
                }, 503
            try:
                response = self.ros_adapter.get_client_status(device_id)
            except Exception as exc:
                if isinstance(exc, TimeoutError):
                    error_code = 504
                elif isinstance(exc, RuntimeError):
                    error_code = 503
                else:
                    self.app.logger.exception("Failed to retrieve device status")
                    error_code = 500

                return {
                    "device_id": device_id,
                    "status": str(exc)
                }, error_code

            return {
                "device_id": device_id,
                "known": response.known,
                "status": response.status
            }, 200

        @self.app.get("/api/v1/monitors/<monitor_id>/image")
        @require_login
        def get_latest_image(monitor_id):
            config = self.config_manager.load()
            if monitor_id not in config["monitors"]:
                return {
                    "monitor_id": monitor_id,
                    "status": f"Unknown monitor {monitor_id}"
                }, 404
            if self.ros_adapter is None:
                return {
                    "monitor_id": monitor_id,
                    "status": f"{monitor_id} Monitoring backend unavailable"
                }, 503
            try:
                latest_image = self.ros_adapter.get_latest_image(monitor_id)
            except Exception as exc:
                if isinstance(exc, KeyError):
                    error_code = 503
                else:
                    self.app.logger.exception("Failed to retrieve device status")
                    error_code = 500

                return {
                    "monitor_id": monitor_id,
                    "status": str(exc)
                }, error_code
            if latest_image is None:
                return "", 204
            age_seconds = time.monotonic() - latest_image["received_monotonic"]
            if age_seconds >= self.MAX_IMAGE_AGE_SECONDS:
                return "", 204
            response = Response(latest_image["image_bytes"], mimetype="image/jpeg")
            response.headers["Cache-Control"] = "no-store"
            # Flask automatically returns HTTP 200 for a successful Response

            return response

        @self.app.get("/api/v1/monitors/<monitor_id>/image/metadata")
        @require_login
        def get_image_metadata(monitor_id):
            config = self.config_manager.load()
            if monitor_id not in config["monitors"]:
                return {
                    "monitor_id": monitor_id,
                    "status": f"Unknown monitor {monitor_id}"
                }, 404
            if self.ros_adapter is None:
                return {
                    "monitor_id": monitor_id,
                    "status": f"{monitor_id} Monitoring backend unavailable"
                }, 503
            try:
                latest_image = self.ros_adapter.get_latest_image(monitor_id)
            except Exception as exc:
                if isinstance(exc, KeyError):
                    error_code = 503
                else:
                    self.app.logger.exception("Failed to retrieve device status")
                    error_code = 500

                return {
                    "monitor_id": monitor_id,
                    "status": str(exc)
                }, error_code
            if latest_image is None:
                return {
                    "monitor_id": monitor_id,
                    "status": "never_seen",
                    "frame_id": None,
                    "capture_uptime_ms": None,
                    "received_at": None,
                    "age_seconds": None
                }, 200

            age_seconds = time.monotonic() - latest_image["received_monotonic"]
            status = "stale" if age_seconds >= self.MAX_IMAGE_AGE_SECONDS else "fresh"
            return {
                "monitor_id": monitor_id,
                "status": status,
                "frame_id": latest_image["frame_id"],
                "capture_uptime_ms": latest_image["capture_uptime_ms"],
                "received_at": latest_image["received_at"],
                "age_seconds": age_seconds
            }, 200

        @self.app.get("/api/v1/monitors/<monitor_id>/faults")
        @require_login
        def get_active_faults(monitor_id):
            config = self.config_manager.load()
            if monitor_id not in config["monitors"]:
                return {
                    "monitor_id": monitor_id,
                    "status": f"Unknown monitor {monitor_id}"
                }, 404
            if self.ros_adapter is None:
                return {
                    "monitor_id": monitor_id,
                    "status": f"{monitor_id} Monitoring backend unavailable"
                }, 503
            try:
                response = self.ros_adapter.get_active_faults(monitor_id)
            except Exception as exc:
                if isinstance(exc, (KeyError, RuntimeError)):
                    error_code = 503
                elif isinstance(exc, TimeoutError):
                    error_code = 504
                else:
                    self.app.logger.exception("Failed to retrieve active faults")
                    error_code = 500
                if error_code == 500:
                    error_message = "Internal server error"
                else:
                    error_message = str(exc)
                return {
                    "monitor_id": monitor_id,
                    "status": error_message
                }, error_code
            return {
                "monitor_id": monitor_id,
                "faults": {
                    "spaghetti": response.spaghetti_active,
                    "runout": response.runout_active,
                    "tangle": response.tangle_active,
                    "stuck": response.stuck_active
                }
            }, 200

        @self.app.get("/api/v1/monitors/<monitor_id>/alarms")
        @require_login
        def get_alarm_status(monitor_id):
            config = self.config_manager.load()
            if monitor_id not in config["monitors"]:
                return {
                    "monitor_id": monitor_id,
                    "status": f"Unknown monitor {monitor_id}"
                }, 404
            if self.ros_adapter is None:
                return {
                    "monitor_id": monitor_id,
                    "status": f"{monitor_id} Monitoring backend unavailable"
                }, 503
            try:
                response = self.ros_adapter.get_alarm_status(monitor_id)
            except Exception as exc:
                if isinstance(exc, (KeyError, RuntimeError)):
                    error_code = 503
                elif isinstance(exc, TimeoutError):
                    error_code = 504
                else:
                    self.app.logger.exception("Failed to retrieve alarm status")
                    error_code = 500
                if error_code == 500:
                    error_message = "Internal server error"
                else:
                    error_message = str(exc)
                return {
                    "monitor_id": monitor_id,
                    "status": error_message
                }, error_code
            return {
                "monitor_id": monitor_id,
                "known": response.known,
                "alarms": {
                    "spaghetti": response.spaghetti_alarm_active,
                    "runout": response.runout_alarm_active,
                    "tangle": response.tangle_alarm_active,
                    "stuck": response.stuck_alarm_active,
                },
                "acknowledged": response.acknowledged
            }, 200

        @self.app.post("/api/v1/monitors/<monitor_id>/alarms/acknowledge")
        @require_login
        @require_csrf
        def acknowledge_alarm(monitor_id):
            config = self.config_manager.load()
            if monitor_id not in config["monitors"]:
                return {
                    "monitor_id": monitor_id,
                    "status": f"Unknown monitor {monitor_id}"
                }, 404
            if self.ros_adapter is None:
                return {
                    "monitor_id": monitor_id,
                    "status": f"{monitor_id} Monitoring backend unavailable"
                }, 503
            try:
                response = self.ros_adapter.acknowledge_alarm(monitor_id)
            except Exception as exc:
                if isinstance(exc, (KeyError, RuntimeError)):
                    error_code = 503
                elif isinstance(exc, TimeoutError):
                    error_code = 504
                else:
                    self.app.logger.exception("Failed to acknowledge alarm")
                    error_code = 500
                if error_code == 500:
                    error_message = "Internal server error"
                else:
                    error_message = str(exc)
                return {
                    "monitor_id": monitor_id,
                    "status": error_message
                }, error_code
            return {
                "monitor_id": monitor_id,
                "success": response.success,
                "message": response.message
            }, 200 if response.success else 409

        @self.app.get("/api/v1/monitors/<monitor_id>/printer/status")
        @require_login
        def get_printer_status(monitor_id):
            config = self.config_manager.load()

            if monitor_id not in config["monitors"]:
                return {
                    "monitor_id": monitor_id,
                    "status": f"Unknown monitor {monitor_id}"
                }, 404

            printer_id = config["monitors"][monitor_id]["printer_id"]

            # Monitor-only device: no printer controller required.
            if printer_id is None:
                return {
                    "monitor_id": monitor_id,
                    "printer_id": None,
                    "associated": False,
                    "known": False,
                    "status": None,
                    "connection_status": None,
                    "message": "No printer associated"
                }, 200

            if self.ros_adapter is None:
                return {
                    "monitor_id": monitor_id,
                    "status": "Monitoring backend unavailable"
                }, 503

            try:
                response = self.ros_adapter.get_printer_status(monitor_id)

            except (KeyError, RuntimeError) as exc:
                return {
                    "monitor_id": monitor_id,
                    "status": str(exc)
                }, 503

            except TimeoutError as exc:
                return {
                    "monitor_id": monitor_id,
                    "status": str(exc)
                }, 504

            except Exception:
                self.app.logger.exception(
                    "Failed to retrieve printer status"
                )
                return {
                    "monitor_id": monitor_id,
                    "status": "Internal server error"
                }, 500

            return {
                "monitor_id": monitor_id,
                "printer_id": printer_id,
                "associated": True,
                "known": response.known,
                "status": response.status,
                "connection_status": response.connection_status,
                "message": response.message
            }, 200

        @self.app.post("/api/v1/monitors/<monitor_id>/faults/reset")
        @require_login
        @require_csrf
        def reset_monitor_faults(monitor_id):
            config = self.config_manager.load()

            if monitor_id not in config["monitors"]:
                return {"monitor_id": monitor_id, "error": "Unknown monitor"}, 404

            if self.ros_adapter is None:
                return {"monitor_id": monitor_id, "error": "Monitoring backend unavailable"}, 503

            try:
                response = self.ros_adapter.reset_faults(monitor_id)

            except (KeyError, RuntimeError) as exc:
                return {"monitor_id": monitor_id, "error": str(exc)}, 503

            except TimeoutError as exc:
                return {"monitor_id": monitor_id, "error": str(exc)}, 504

            except Exception:
                self.app.logger.exception("Failed to reset monitor faults")
                return {"monitor_id": monitor_id, "error": "Internal server error"}, 500

            return {
                "monitor_id": monitor_id,
                "success": response.success,
                "message": response.message
            }, 200 if response.success else 409

        @self.app.post("/api/v1/monitors/<monitor_id>/printer/resume")
        @require_login
        @require_csrf
        def resume_printer(monitor_id):
            config = self.config_manager.load()

            if monitor_id not in config["monitors"]:
                return {"monitor_id": monitor_id, "error": "Unknown monitor"}, 404

            printer_id = config["monitors"][monitor_id]["printer_id"]

            if printer_id is None:
                return {
                    "monitor_id": monitor_id,
                    "error": "No printer associated"
                }, 409

            printer_config = config["printers"][printer_id]

            if printer_config["backend"] == "none":
                return {
                    "monitor_id": monitor_id,
                    "error": "Printer control is disabled"
                }, 409

            if self.ros_adapter is None or self.runtime_config is None:
                return {
                    "monitor_id": monitor_id,
                    "error": "Monitoring backend unavailable"
                }, 503

            runtime_monitor = self.runtime_config["monitors"].get(monitor_id)
            runtime_printer = self.runtime_config["printers"].get(printer_id)

            if (
                    runtime_monitor != config["monitors"][monitor_id]
                    or runtime_printer != printer_config
            ):
                return {
                    "monitor_id": monitor_id,
                    "error": "Configuration changed; restart required before printer control"
                }, 409

            try:
                response = self.ros_adapter.resume_printer(monitor_id)

            except (KeyError, RuntimeError) as exc:
                return {"monitor_id": monitor_id, "error": str(exc)}, 503

            except TimeoutError as exc:
                return {"monitor_id": monitor_id, "error": str(exc)}, 504

            except Exception:
                self.app.logger.exception("Failed to request printer resume")
                return {"monitor_id": monitor_id, "error": "Internal server error"}, 500

            outcome = response.outcome.lower()

            if outcome == "accepted":
                http_status = 202
            elif outcome == "already_in_target_state":
                http_status = 200
            elif outcome in ("rejected", "unsupported"):
                http_status = 409
            else:
                http_status = 502

            return {
                "monitor_id": monitor_id,
                "printer_id": printer_id,
                "outcome": response.outcome,
                "message": response.message
            }, http_status

        @self.app.get('/api/v1/telegram/credentials')
        @require_login
        def get_telegram_credentials_status():
            try:
                self.secrets_manager.load()
                return {"configured": True}, 200
            except FileNotFoundError:
                return {"configured": False}, 200
            except ValueError:
                return {"error": "Invalid Telegram credentials configuration"}, 500
            except yaml.YAMLError:
                return {"error": "Invalid YAML syntax"}, 500
            except PermissionError:
                return {"error": "Cannot access Telegram secrets file securely"}, 500
            except OSError:
                return {"error": "Failed to access Telegram secrets file"}, 500

        @self.app.patch("/api/v1/telegram/credentials")
        @require_login
        @require_csrf
        def update_telegram_credentials():
            data = request.get_json(silent=True)

            if not isinstance(data, dict):
                return {"error": "Request body must be a JSON object"}, 400

            allowed_fields = {"bot_token", "chat_id"}

            if set(data) - allowed_fields:
                return {"error": "Unsupported credential fields"}, 400

            if not data:
                return {"error": "At least one credential field is required"}, 400

            for field, value in data.items():
                if not isinstance(value, str):
                    return {"error": f"{field} must be a string"}, 400

                if value and value != value.strip():
                    return {"error": f"{field} contains surrounding or invalid whitespace"}, 400

            with self.secrets_lock:
                try:
                    try:
                        existing = self.secrets_manager.load()

                    except FileNotFoundError:
                        if not self.secrets_manager.config_path.parent.is_dir():
                            return {"error": "Secrets directory does not exist"}, 500

                        existing = {"token": "", "chat_id": ""}

                    # Empty or omitted fields preserve the saved credentials.
                    bot_token = data.get("bot_token") or existing["token"]
                    chat_id = data.get("chat_id") or existing["chat_id"]

                    if not bot_token or not chat_id:
                        return {
                            "error": "Both bot token and chat ID are required for initial setup"
                        }, 400

                    updated_secrets = {
                        "telegram": {
                            "bot_token": bot_token,
                            "chat_id": chat_id
                        }
                    }

                    # Reuse the existing validation logic.
                    try:
                        self.secrets_manager.validate(updated_secrets)
                    except ValueError:
                        return {"error": "Invalid Telegram credentials"}, 400

                    changed = (
                            bot_token != existing["token"]
                            or chat_id != existing["chat_id"]
                    )

                    if changed:
                        self.secrets_manager.save(updated_secrets)

                    return {
                        "status": "updated" if changed else "unchanged",
                        "restart_required": changed
                    }, 200

                except PermissionError:
                    return {"error": "Cannot access Telegram secrets file securely"}, 500

                except (ValueError, yaml.YAMLError):
                    return {"error": "Existing Telegram secrets configuration is invalid"}, 500

                except OSError:
                    return {"error": "Failed to access or save Telegram credentials"}, 500

        @self.app.post("/api/v1/telegram/test")
        @require_login
        @require_csrf
        def send_telegram_test():
            # Load saved credentials.
            try:
                with self.secrets_lock:
                    credentials = self.secrets_manager.load()

            except FileNotFoundError:
                return {"error": "Telegram credentials are not configured"}, 409

            except (PermissionError, ValueError, yaml.YAMLError, OSError):
                return {"error": "Cannot read Telegram credentials securely"}, 500

            token = credentials["token"]
            chat_id = credentials["chat_id"]

            url = f"https://api.telegram.org/bot{token}/sendMessage"

            payload = {
                "chat_id": chat_id,
                "text": "✅ 3D Fault Detector — Telegram test notification."
            }

            try:
                response = requests.post(
                    url,
                    json=payload,
                    timeout=(3, 5)
                )

            except requests.exceptions.Timeout:
                return {"error": "Telegram request timed out"}, 504

            except requests.exceptions.ConnectionError:
                return {"error": "Cannot connect to Telegram"}, 503

            except requests.exceptions.RequestException:
                return {"error": "Telegram request failed"}, 502

            # Check Telegram's HTTP response.
            if response.status_code in (401, 404):
                return {"error": "Telegram rejected the bot token"}, 422

            if response.status_code == 400:
                return {
                    "error": "Telegram rejected the request. Check the chat ID and start the bot first."
                }, 422

            if response.status_code == 403:
                return {
                    "error": "The Telegram bot cannot send messages to this chat."
                }, 422

            if response.status_code == 429:
                return {"error": "Telegram rate limit reached. Try again later."}, 503

            if response.status_code != 200:
                return {"error": "Telegram service returned an error"}, 502

            # HTTP 200 alone is insufficient: verify Telegram's JSON result.
            try:
                result = response.json()
            except ValueError:
                return {"error": "Invalid response from Telegram"}, 502

            if not isinstance(result, dict) or result.get("ok") is not True:
                return {"error": "Telegram did not confirm the notification"}, 502

            return {
                "status": "sent",
                "message": "Telegram accepted the test notification"
            }, 200

        @self.app.get("/api/v1/monitors/<monitor_id>/monitoring/status")
        @require_login
        def get_monitoring_status(monitor_id):

            config = self.config_manager.load()

            if monitor_id not in config["monitors"]:
                return {"error": "Unknown monitor"}, 404

            if self.ros_adapter is None:
                return {"error": "Monitoring backend unavailable"}, 503

            try:
                response = self.ros_adapter.get_monitoring_status(monitor_id)

            except (KeyError, RuntimeError):
                return {"error": "Monitoring service unavailable"}, 503

            except TimeoutError:
                return {"error": "Monitoring service timed out"}, 504

            except Exception:
                self.app.logger.exception("Failed to retrieve monitoring status")
                return {"error": "Internal server error"}, 500

            return {
                "monitor_id": monitor_id,
                "active": response.active
            }, 200

        @self.app.post("/api/v1/monitors/<monitor_id>/monitoring/start")
        @require_login
        @require_csrf
        def start_monitoring(monitor_id):
            config = self.config_manager.load()
            if monitor_id not in config["monitors"]:
                return {"error": "Unknown monitor"}, 404

            if self.ros_adapter is None:
                return {"error": "Monitoring backend unavailable"}, 503

            try:
                response = self.ros_adapter.start_monitoring(monitor_id)

            except (KeyError, RuntimeError):
                return {"error": "Monitoring service unavailable"}, 503

            except TimeoutError:
                return {"error": "Monitoring service timed out"}, 504

            except Exception:
                self.app.logger.exception("Failed to retrieve monitoring status")
                return {"error": "Internal server error"}, 500

            return {
                "monitor_id": monitor_id,
                "success": response.success,
                "message": response.message
            }, 200 if response.success else 409

        @self.app.post("/api/v1/monitors/<monitor_id>/monitoring/end")
        @require_login
        @require_csrf
        def end_monitoring(monitor_id):
            config = self.config_manager.load()
            if monitor_id not in config["monitors"]:
                return {"error": "Unknown monitor"}, 404

            if self.ros_adapter is None:
                return {"error": "Monitoring backend unavailable"}, 503

            try:
                response = self.ros_adapter.end_monitoring(monitor_id)

            except (KeyError, RuntimeError):
                return {"error": "Monitoring service unavailable"}, 503

            except TimeoutError:
                return {"error": "Monitoring service timed out"}, 504

            except Exception:
                self.app.logger.exception("Failed to retrieve monitoring status")
                return {"error": "Internal server error"}, 500

            return {
                "monitor_id": monitor_id,
                "success": response.success,
                "message": response.message
            }, 200 if response.success else 409



        


if __name__ == "__main__":
    web_ui_manager = UIManager()

    if "--test" in sys.argv:
        from tempfile import TemporaryDirectory
        from unittest.mock import Mock

        ui = web_ui_manager
        ui.ros_adapter = Mock()
        ui.ros_adapter.get_node_names_and_namespaces.return_value = []

        client = ui.app.test_client()

        with TemporaryDirectory() as temp_dir:

            # =========================================================
            # WEB UI HEALTH ENDPOINT TESTS
            # =========================================================

            print("\nTesting Web UI Health Endpoint...")

            anonymous_client = ui.app.test_client()

            expected_health = {
                "application": "fault-detector",
                "component": "web-ui",
                "status": "ok"
            }

            # TEST 1 — Successful health response
            response = anonymous_client.get("/health")

            assert response.status_code == 200
            assert response.is_json
            assert response.json == expected_health

            print("TEST 1 PASSED — Health response")

            # TEST 2 — Unsupported HTTP method
            response = anonymous_client.post("/health")

            assert response.status_code == 405

            print("TEST 2 PASSED — HTTP method restriction")

            # TEST 3 — Independence from ROS monitoring
            original_adapter = ui.ros_adapter

            try:
                ui.ros_adapter = None

                response = anonymous_client.get("/health")

                assert response.status_code == 200
                assert response.json == expected_health

            finally:
                ui.ros_adapter = original_adapter

            print("TEST 3 PASSED — ROS independence")

            # TEST 4 — Protected endpoints remain protected
            response = anonymous_client.get("/api/v1/config")

            assert response.status_code == 401

            print("TEST 4 PASSED — Authentication preserved")

            print("\nALL HEALTH ENDPOINT TESTS PASSED!")

    else:
        # =========================================================
        # NORMAL WEB UI STARTUP
        # =========================================================

        import rclpy
        from rclpy.executors import SingleThreadedExecutor
        from dashboard_ros_adapter import DashboardROSAdapter
        import signal
        from rclpy.signals import SignalHandlerOptions

        rclpy.init(args=None,
        signal_handler_options=SignalHandlerOptions.NO)

        config = web_ui_manager.config_manager.load()
        web_ui_manager.runtime_config = config

        monitor_ids = config["monitors"].keys()

        dashboard_ros_adapter = DashboardROSAdapter(monitor_ids)

        ros_executor = SingleThreadedExecutor()
        ros_executor.add_node(dashboard_ros_adapter)

        web_ui_manager.ros_adapter = dashboard_ros_adapter

        thread = threading.Thread(target=ros_executor.spin)
        thread.start()

        try:
            signal.signal(signal.SIGTERM, signal.default_int_handler)
            web_ui_manager.app.run(
                host="127.0.0.1",
                port=5000,
                use_reloader=False
            )

        finally:
            ros_executor.shutdown()
            thread.join()

            dashboard_ros_adapter.destroy_node()
            rclpy.shutdown()
