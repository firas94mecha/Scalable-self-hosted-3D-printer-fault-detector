from flask import Flask, request
import os

# python -c "from werkzeug.security import generate_password_hash; import getpass; print(generate_password_hash(getpass.getpass('Admin password: ')))"
# python -c "import secrets; print(secrets.token_hex(32))"
# $env:FAULT_DETECTOR_ADMIN_PASSWORD_HASH = 'PASTE_YOUR_HASH_HERE'
#
# $env:FAULT_DETECTOR_WEB_SECRET_KEY = 'PASTE_YOUR_SECRET_HERE'

class UIManager:
    def __init__(self):
        self.app = Flask(__name__)
        self.get_health_endpoint = "/health"
        self.get_login_endpoint = "/login"
        self.password_hash = os.environ.get("FAULT_DETECTOR_ADMIN_PASSWORD_HASH")
        self.app.secret_key = os.environ.get("FAULT_DETECTOR_WEB_SECRET_KEY")

        @self.app.get(self.get_health_endpoint)
        def get_health():
            return {"status": "ok"}

        @self.app.get(self.get_login_endpoint)
        def get_login():
            if self.password_hash is None or len(self.password_hash) == 0:
                print("missing password hash")
                return {"status": "not ok"}
            if self.app.secret_key is None or len(self.app.secret_key) == 0:
                print("missing secret_key")
                return {"status": "not ok"}
            print("success!")
            return {"status": "ok"}




if __name__ == "__main__":
    web_ui_manager = UIManager()
    web_ui_manager.app.run(host="127.0.0.1", port=5000)
