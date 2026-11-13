from flask import Flask, request, session
import os
from werkzeug.security import check_password_hash
from functools import wraps
import sys
import secrets
from config_manager import ConfigManager
import re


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
            try:
                self.config_manager._identifier(device_json["device_id"], "Device ID")
            except ValueError as exc:
                return {"error": str(exc)}, 400

            curent_config = self.config_manager.load()
            if device_json["device_id"] in curent_config["devices"]:
                return {"error": "Device already registered"}, 409

            return {
                "status": "validated",
                "device_id": device_json["device_id"]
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

        response = client.post("/api/v1/devices", json={}, headers=csrf_headers)
        assert response.status_code == 400

        response = client.post("/api/v1/devices", json={"device_id": 123}, headers=csrf_headers)
        assert response.status_code == 400

        response = client.post("/api/v1/devices", json={"device_id": "client 03"}, headers=csrf_headers)
        assert response.status_code == 400

        response = client.post("/api/v1/devices", json={"device_id": "printer-client-01"}, headers=csrf_headers)
        assert response.status_code == 409

        response = client.post("/api/v1/devices", json={"device_id": "printer-client-03"}, headers=csrf_headers)
        assert response.status_code == 200

        print("Tests passed!")

    else:
        web_ui_manager.app.run(
            host="127.0.0.1",
            port=5000
        )
