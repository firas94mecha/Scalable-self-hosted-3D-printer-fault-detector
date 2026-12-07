# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Desktop-authorized setup and recovery. No reusable authorization grants.

The existing UIManager before_request hook enforces local access and checks
security state; its require_csrf decorator is applied to both endpoints.
"""
import re
import subprocess
import threading
import time

from flask import g, request, session
from admin_account_manager import AccountStateError
from admin_graphical_auth import (
    authorize_graphically, GraphicalAuthorizationError,
    GraphicalAuthorizationBusy,
)

OPERATIONS = {
    "setup-protected": "Create password-protected Fault Detector access",
    "setup-passwordless": "Allow passwordless Fault Detector access for local users",
    "reset-password": "Reset the Fault Detector administrator password",
}


def confirm_desktop_request(operation, code):
    """Match the browser request to a native confirmation, then request PAM via Polkit."""
    if operation not in OPERATIONS or not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
        raise ValueError("Invalid desktop confirmation request")
    try:
        result = subprocess.run([
            "/usr/bin/zenity", "--question", "--no-markup",
            "--title=3D Fault Detector — Security request",
            "--text=" + OPERATIONS[operation] + "\n\nBrowser confirmation code: " + code
            + "\n\nContinue only if you personally requested this action and the code matches your browser.",
            "--ok-label=Continue", "--cancel-label=Cancel", "--timeout=45",
        ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, check=False, timeout=50)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GraphicalAuthorizationError("Desktop confirmation unavailable") from exc
    if result.returncode != 0:
        raise GraphicalAuthorizationError("Desktop confirmation cancelled or unavailable")
    authorize_graphically(operation)


def register_graphical_admin_routes(ui, require_csrf):
    """Call once in UIManager.__init__ after account manager initialization."""
    app = ui.app
    manager = ui.admin_account_manager
    security = ui.admin_security
    # One in-flight prompt + mutation per backend. The existing manager lock
    # separately serializes durable mutations, including the terminal CLI.
    prompt_lock = threading.Lock()
    next_attempt = 0.0
    cooldown_seconds = 5

    def error(message, status):
        return {"error": message, "status": message}, status

    def parse_body():
        if not request.is_json or request.content_length is None or request.content_length > 16384:
            raise ValueError("Invalid request body")
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Invalid request body")
        code = data.get("confirmation_code")
        if not isinstance(code, str) or not re.fullmatch(r"[0-9]{6}", code):
            raise ValueError("Invalid desktop confirmation code")
        return data, code

    def validate_password(password, confirmation):
        manager._validate_password(password)
        try:
            password.encode("utf-8")
        except UnicodeError as exc:
            raise ValueError("Invalid password encoding") from exc
        if not isinstance(confirmation, str) or password != confirmation:
            raise ValueError("Passwords do not match")
        return password

    def perform(operation, code, action):
        nonlocal next_attempt
        if not prompt_lock.acquire(blocking=False):
            return error("Another desktop authorization is in progress", 429)
        attempted = False
        try:
            if time.monotonic() < next_attempt:
                return error("Wait a few seconds before trying again", 429)
            attempted = True
            # No filesystem lock is held while the user responds to dialogs.
            confirm_desktop_request(operation, code)
            # The closure captures only this validated request's parameters.
            # No token or authorization result is sent back to the browser.
            action()
            session.clear()
            return {"status": "ok", "redirect": "/dashboard" if operation == "setup-passwordless" else "/login"}, (200 if operation == "reset-password" else 201)
        except GraphicalAuthorizationBusy:
            return error("Another desktop authorization is in progress", 429)
        except GraphicalAuthorizationError:
            return error("Linux authorization cancelled, denied or unavailable. Use the terminal fallback if necessary.", 403)
        except AccountStateError:
            return error("Administrator state changed; reload and try again", 409)
        except (OSError, ValueError, RuntimeError):
            app.logger.error("Graphical administrator operation failed")
            return error("Administrator security unavailable", 503)
        finally:
            if attempted:
                next_attempt = time.monotonic() + cooldown_seconds
            prompt_lock.release()

    @app.post("/api/v1/admin/setup/graphical")
    @require_csrf
    def graphical_setup():
        if not g.admin_setup_required:
            return error("Administrator is already configured", 409)
        try:
            data, code = parse_body()
            enabled = data.get("password_enabled")
            if type(enabled) is not bool:
                raise ValueError("Invalid access mode")
            fields = {"confirmation_code", "password_enabled"}
            if enabled:
                fields |= {"password", "confirmation"}
            else:
                fields.add("accept_passwordless")
            if set(data) != fields:
                raise ValueError("Invalid setup fields")
            if not enabled and data["accept_passwordless"] is not True:
                raise ValueError("Confirm the risks of passwordless access")
            password = validate_password(data["password"], data["confirmation"]) if enabled else None
        except ValueError as exc:
            return error(str(exc), 400)
        try:
            # Capture the pending token before authorization. A CLI setup or
            # change of setup state during the dialog will invalidate this attempt.
            token = security.local_setup_token()
        except AccountStateError:
            return error("Administrator setup is no longer available", 409)
        except (OSError, ValueError, RuntimeError):
            return error("Administrator security unavailable", 503)
        return perform("setup-protected" if enabled else "setup-passwordless", code,
                       lambda: security.complete_setup(token, password))

    @app.post("/api/v1/admin/password/reset")
    @require_csrf
    def graphical_reset():
        if g.admin_setup_required or not g.admin_status or not g.admin_status["password_enabled"]:
            return error("Password recovery is not available in the current state", 409)
        try:
            data, code = parse_body()
            if set(data) != {"confirmation_code", "new_password", "confirmation"}:
                raise ValueError("Invalid recovery fields")
            password = validate_password(data["new_password"], data["confirmation"])
        except ValueError as exc:
            return error(str(exc), 400)
        expected_revision = g.admin_status["auth_revision"]

        def reset_if_unchanged():
            # Check and update under the SAME lock. A password change, disable
            # or CLI reset while the dialog was open must not be overwritten.
            with manager._locked():
                account = manager._load()
                if security._check_consistency(security._load(), account):
                    raise AccountStateError("Setup pending")
                if not account["password_enabled"] or account["auth_revision"] != expected_revision:
                    raise AccountStateError("Account state changed")
                manager._replace_password(account, password)

        return perform("reset-password", code, reset_if_unchanged)
