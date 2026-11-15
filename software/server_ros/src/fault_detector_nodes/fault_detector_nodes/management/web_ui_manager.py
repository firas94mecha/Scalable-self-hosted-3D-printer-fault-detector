from flask import Flask, request, session, render_template, redirect, url_for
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
        self.app = Flask(__name__,
                        template_folder="web_ui/templates",
                        static_folder="web_ui/static")
        self.app.config.update({"SESSION_COOKIE_HTTPONLY": True})
        self.app.config.update({"SESSION_COOKIE_SAMESITE": "Lax"})
        self.app.config.update({"SESSION_COOKIE_SECURE": False})
        self.password_hash = os.environ.get("FAULT_DETECTOR_ADMIN_PASSWORD_HASH")
        self.app.secret_key = os.environ.get("FAULT_DETECTOR_WEB_SECRET_KEY")
        self.config_yaml_path = os.environ.get("FAULT_DETECTOR_CONFIG_FILE_TEST") # FAULT_DETECTOR_CONFIG_FILE_TEST #FAULT_DETECTOR_CONFIG_FILE
        if self.password_hash is None or len(self.password_hash) == 0:
            raise RuntimeError("missing password hash")
        if self.app.secret_key is None or len(self.app.secret_key) == 0:
            raise RuntimeError("missing secret key")
        if self.config_yaml_path is None or len(self.config_yaml_path) == 0:
            raise RuntimeError("Missing config.yaml")

        self.config_manager = ConfigManager(self.config_yaml_path)
        self.config = {}

        self.config_lock = threading.Lock()

        self.ros_adapter = None

        @self.app.get("/health")
        def get_health():
            return {"status": "ok"}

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



if __name__ == "__main__":
    web_ui_manager = UIManager()
    if "--test" in sys.argv:
        from getpass import getpass

        client = web_ui_manager.app.test_client()

        token = client.get("/csrf-token").json["csrf_token"]
        csrf_headers = {"X-CSRF-Token": token}
        response = client.get("/login")
        assert response.status_code == 200
        assert response.content_type.startswith("text/html")

        # response = client.post("/login",
        #                        json={"password": getpass("Admin password: ")},
        #                        headers=csrf_headers)
        # assert response.status_code == 200
        
    else:
        import rclpy
        from rclpy.executors import SingleThreadedExecutor
        from dashboard_ros_adapter import DashboardROSAdapter
        


        rclpy.init(args=None)
        dashboard_ros_adapter = DashboardROSAdapter()
        ros_executor = SingleThreadedExecutor()
        ros_executor.add_node(dashboard_ros_adapter)
        web_ui_manager.ros_adapter = dashboard_ros_adapter
        assert web_ui_manager.ros_adapter is dashboard_ros_adapter
        thread = threading.Thread(target = ros_executor.spin)
        thread.start()
        try:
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
       
