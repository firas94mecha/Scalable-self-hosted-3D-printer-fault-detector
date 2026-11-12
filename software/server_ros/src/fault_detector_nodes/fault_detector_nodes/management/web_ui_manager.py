from flask import Flask, request, session
import os
from werkzeug.security import check_password_hash
from functools import wraps
import sys
import secrets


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
        self.password_hash = os.environ.get("FAULT_DETECTOR_ADMIN_PASSWORD_HASH")
        self.app.secret_key = os.environ.get("FAULT_DETECTOR_WEB_SECRET_KEY")
        if self.password_hash is None or len(self.password_hash) == 0:
            raise RuntimeError("missing password hash")
        if self.app.secret_key is None or len(self.app.secret_key) == 0:
            raise RuntimeError("missing secret key")

        @self.app.get("/health")
        def get_health():
            return {"status": "ok"}

        @self.app.get("/login")
        def get_login():
            return {"status": "ok"}, 200

        @self.app.post("/login")
        def login():
            json_password = request.get_json(silent=True)
            if not isinstance(json_password, dict):
                return {"status": "Json is not dictionary"}, 400
            if "password" not in json_password:
                return {"status": "Json is missing password field"}, 400
            user_password = json_password["password"]
            if type(user_password) is not str:
                return {"status": "Password is not string"}, 400
            if len(user_password)==0:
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
            if not "csrf_token" in session:
               session["csrf_token"] = secrets.token_urlsafe(32)
            return {"csrf_token": session["csrf_token"]}, 200

    
if __name__ == "__main__":
    web_ui_manager = UIManager()

    if "--test" in sys.argv:
        from getpass import getpass

        client = web_ui_manager.app.test_client()

        token = client.get("/csrf-token").json["csrf_token"]
        client.post("/login", json={"password": getpass("Admin password: ")})
        response = client.post("/logout", headers={"X-CSRF-Token": token})
        assert response.status_code == 200

        print("Tests passed!")

    else:
        web_ui_manager.app.run(
            host="127.0.0.1",
            port=5000
        )

