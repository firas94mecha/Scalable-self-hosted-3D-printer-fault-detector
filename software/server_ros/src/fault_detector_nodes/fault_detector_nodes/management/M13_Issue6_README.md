# M13 — Device Credential Management in the Existing Web UI

Prepared against the supplied `web_ui_manager(10).py`, `configuration(4).html/.js/.css`, and `device_credential_manager(1).py` (November 18, 2026).

## What's included

- `web_ui_manager.py`: the original manager plus four device-credential API routes.
- `web_ui/templates/configuration.html`: the original page plus **07 — ESP32-CAM device security** panel.
- `web_ui/static/js/configuration.js`: client-side status, issue, rotate, revoke, one-time token copy/dismiss.
- `web_ui/static/css/configuration.css`: styles for the new panel.
- `test/test_device_credentials_web_ui.py`: isolated Flask tests using temporary YAML/JSON, **never your actual devices or credential store**.

No changes to the existing ESP32-CAM or ROS receiver are required for this web management step. The existing `device_credential_manager.py` and `config_manager.py` remain the source of truth.

## Install (do not overwrite an unknown newer version)

1. **Back up or commit** your current Web UI files. Confirm they match the supplied November 18 versions before replacing them; otherwise port the new sections manually.
2. Replace `web_ui_manager.py` in the directory where you currently run it, **alongside** your existing `config_manager.py`, `secrets_manager.py`, and `device_credential_manager.py` (the new file imports those modules directly, consistent with your current Web UI imports).
3. Copy the three `web_ui/...` files to the matching `web_ui/templates` and `web_ui/static` directories next to `web_ui_manager.py`.
4. Copy the test file to a `test/` directory and run tests as shown below.
5. Set the *same credential path for both UI and ROS*:

   ```bash
   export FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE="$HOME/.config/fault-detector/device_credentials.json"
   ```

   This variable is optional only if your Web UI's `FAULT_DETECTOR_CONFIG_FILE` is in the **same directory** as the credentials JSON and ROS uses its normal default. When ROS uses `device_credentials_file:=...`, set this variable to that exact absolute path before launching the Web UI.
6. Keep your existing admin password hash, Web UI secret key, config YAML, and Telegram secrets environment variables as already configured. This patch does not create a new admin password.
7. Stop/restart **only the Web UI process** to load the updated routes and HTML/JS. No ROS restart is necessary for token changes to devices already registered in the *running* receiver. A **new device registration** still requires a ROS restart to pick up the new device registry.

## API contract

All endpoints are in the **management Web UI Flask app**, not the ESP32 frame receiver (`/api/v1/frames`). The GET requires the existing admin session. All POST endpoints require the existing admin session **and** `X-CSRF-Token`.

| HTTP | Route | Successful status | Response |
| --- | --- | --- | --- |
| GET | `/api/v1/devices/<device_id>/credentials` | 200 | `{device_id, configured, revoked}` only |
| POST | `/api/v1/devices/<device_id>/credentials` | 201 | `{status:"created", device_id, configured, revoked, token}` |
| POST | `/api/v1/devices/<device_id>/credentials/rotate` | 200 | `{status:"rotated", device_id, configured, revoked, token}` |
| POST | `/api/v1/devices/<device_id>/credentials/revoke` | 200 | `{status:"revoked" or "unchanged", device_id, configured, revoked}` |

Other responses: `401` not logged in, `403` missing or incorrect CSRF, `404` unknown registered device or missing existing credential for revoke/rotate, `409` issue requested for an existing credential, `503` corrupt, unreadable or unavailable config/credential store. Raw token and hash never appear in status or revoke responses. Token responses include `Cache-Control: no-store, private` and no-referrer headers.

The credential manager only stores SHA-256 hashes, with owner-only file permissions on POSIX. Tokens are returned to the administrator **once**; if lost, rotate. Rotation immediately invalidates the old token and re-enables a revoked credential. Revocation immediately prevents the device from sending accepted frames.

## UI flow

1. Log in to your existing Web UI at `http://127.0.0.1:5000`.
2. Open **Configuration → 07 ESP32-CAM device security**.
3. Select a *registered* device. See status (`not configured`, `active`, or `revoked`).
4. Click **Issue token** for a new credential; or **Rotate token** when one exists; or **Revoke token** to block a device.
5. On issue/rotate, copy the token immediately and provision the matching ESP32-CAM with `SET TOKEN <token>` and `SAVE`, then restart the ESP32-CAM. Close the token panel afterward.

The one-time token is displayed in a read-only input field in memory, **not written to browser storage**. The copy button uses the clipboard API; on insecure origins other than localhost this may be unavailable, so select/copy manually. Clear your clipboard afterward.

## Tests

Run in the same Python environment you use for the existing Web UI, which must have Flask, Werkzeug, PyYAML and `requests` installed. From the directory containing `web_ui_manager.py` and the other management modules:

```bash
python3 -m unittest discover -s test -p 'test_device_credentials_web_ui.py' -v
```

Tests use a temporary `config.yaml`, temporary `device_credentials.json`, and dummy Telegram credentials. They do not call ROS or a physical ESP32-CAM. They cover login/CSRF, issue, duplicate issue, rotate, revoke, per-device isolation, registered-device authorization, corrupted credential file, and non-caching token responses.

**Verification status when generated:** Python files pass `py_compile`; JS passes `node --check`; the existing `DeviceCredentialManager` test suite passes 8/8. **The Flask integration tests were not runnable here** because Flask isn't installed in this artifact environment. Run the included test suite before using the UI against your real credential file.

## Security and deployment cautions

- The existing web server binds to **`127.0.0.1:5000`**. Keep the Web UI loopback-only while it uses HTTP. Do **not** switch it to `0.0.0.0` and expose token operations over unencrypted HTTP.
- Device requests currently use HTTP bearer tokens, so someone who can capture traffic on the device network may steal a token. This patch does **not** solve transport security. Production/untrusted-network deployment requires TLS on both the device upload path (with certificate verification on ESP32) and management interface, plus appropriate cookie settings and a secure reverse-proxy configuration.
- Your current UI sets `SESSION_COOKIE_SECURE=False` for local HTTP. Switch to secure cookies when deploying behind correctly configured HTTPS; do not assume that this patch automatically hardens general Web UI sessions.
- Do not log raw token responses or use browser network HAR exports containing them. Do not add token values to config YAML, ROS parameters, Git, or screenshots.
- The existing credential manager uses a **process-local lock**. It is designed for a single management writer. Don't run multiple independent writer processes against one JSON file without adding inter-process locking or a transactional store.
- Do not test rotation/revocation while a printer is actively printing. Recovery requires physical serial provisioning, and an already revoked or rotated token remains unusable until replaced.
