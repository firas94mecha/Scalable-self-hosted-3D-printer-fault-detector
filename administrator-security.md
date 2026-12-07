# Administrator Security

## Overview

The Fault Detector provides a single-administrator security system for its localhost management interface. Password protection is optional, and no username or external authentication service is required.

## Initial Setup

On the first application launch, the administrator chooses between password-protected and passwordless operation.

Graphical initial setup uses native Linux authentication through Polkit. A local terminal-token fallback is available. No manual password-hash generation, signing-key generation or setup-token entry is required when graphical authentication is available.

## Headless initial setup

Start the Web UI first using `bash software/server_ros/launcher/start_web_ui.sh` from the repository root. In a separate interactive Bash terminal, as the same non-root application owner and from the repository root:

```bash
(
    source software/server_ros/launcher/load_environment.sh || exit 1
    cd software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management || exit 1
    python3 admin_web_security.py show-setup-token
)
```

The command returns the pending one-time setup token. Do not record or share it. Select **Use a terminal setup code instead** in the setup page. If the page cannot be used, the following local API fallback creates a password-protected account. From the repository root, with the Web UI running:

```bash
software/server_ros/.venv/bin/python3 -c '
import requests
from getpass import getpass

with requests.Session() as session:
    session.trust_env = False
    base = "http://127.0.0.1:5000"
    response = session.get(base + "/csrf-token", timeout=5)
    response.raise_for_status()
    csrf = response.json()["csrf_token"]
    token = getpass("One-time setup token: ")
    password = getpass("New administrator password: ")
    confirmation = getpass("Confirm password: ")
    if not password or password != confirmation:
        raise SystemExit("Passwords are empty or do not match.")
    response = session.post(base + "/setup", timeout=15,
        headers={"X-CSRF-Token": csrf},
        json={"setup_token": token, "password_enabled": True,
              "password": password, "confirmation": confirmation})
    response.raise_for_status()
    print("Setup HTTP status:", response.status_code)
'
```

A successful request returns HTTP 201. Open `/login` and authenticate. The setup token is invalidated on successful setup and cannot be retrieved again. Do not attempt setup again if the administrator already exists; use password recovery. The terminal setup backend was validated; the current setup template contains the terminal setup code field; actual headless browser acceptance remains pending.

## Password Management

The Account page allows the administrator to:

- Enable password protection.
- Disable password protection.
- Change the existing password.
- Log out.

Passwords must contain between 1 and 128 characters. Strong passwords are recommended.

Disabling or changing an existing password requires verification of the current password.

## Password Recovery

Select **Forgot your password?** on the login page.

Enter and confirm a new password, approve the native desktop confirmation dialog and authenticate using the Linux account.

Successful recovery invalidates previous authenticated sessions.

For headless installations, terminal-based recovery remains available:

```bash
python3 admin_web_security.py reset-password
```

Execute the command as the installation owner in an interactive terminal, after sourcing `software/server_ros/launcher/load_environment.sh` from the repository root and changing into `software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management`. This ensures the CLI selects the same private administrator state as Flask.

## Graphical Authentication Installation

Install the launcher with graphical authentication support:

```bash
./software/server_ros/launcher/install_launcher.sh --with-polkit
```

Installing the system-wide Polkit policy requires administrative privileges. Normal application operation does not require root privileges.

## Credential Storage

Administrator security files are stored by default in `~/.config/fault-detector/`.

| File | Purpose |
|---|---|
| `admin.json` | Password hash, protection mode and authentication revision |
| `admin.json.lock` | Cross-process synchronization |
| `web_security.json` | Flask signing key and initial setup authorization |

Credential files are protected using restrictive filesystem permissions, ownership validation, atomic replacement and filesystem synchronization.

Plaintext administrator passwords are never stored.

## Security Mechanisms

- Salted scrypt password hashing.
- Persistent, randomly generated Flask signing key.
- Authentication revision validation.
- CSRF protection.
- Basic login rate limiting.
- Localhost-only management access.
- Native Linux authentication for graphical setup and password recovery.
- Protection against concurrent credential modifications.
- Fail-closed behavior for invalid credential stores.

## Legacy Installations

Existing supported environment-based password hashes are migrated automatically into persistent credential storage.

After successful migration, the following environment variables are no longer required:

- `FAULT_DETECTOR_ADMIN_PASSWORD_HASH`
- `FAULT_DETECTOR_WEB_SECRET_KEY`

## Limitations

The application is intended for a single administrator operating a local, self-hosted installation.

Passwordless operation permits access by other local users and applications.

Linux re-authentication protects the supported recovery workflow but cannot protect against arbitrary code execution under the installation owner's operating-system account.

Graphical authentication requires an active desktop authentication agent and a compatible Polkit policy. Headless installations can use the terminal fallback.

Administrator security changes do not restart ROS monitoring or modify printer configurations.

## Deployment and credential exposure

Keep password protection enabled on shared hosts. Use a trusted local Linux account and an isolated device network. The Web UI is localhost-only; the ESP32 receiver is a separate HTTP service (port 8080 by default), with bearer-token authentication but no transport encryption. Password protection in the Web UI does not encrypt ESP32 traffic. See the [device security considerations](docs/esp32_cam_provisioning_and_authentication.md#9-security-considerations-and-deployment-limits) and [remote access instructions](docs/installation.md#3-first-launch).

The installer keeps private configuration outside the repository. Treat `web.env` as executable shell input: it is sourced by the launcher, not parsed as inert data. Only use trusted owner-controlled contents. Do not weaken its permissions (0600 or 0400), or expose private configuration, backups, logs or runtime snapshots. Device credentials are stored as SHA-256 hashes of randomly generated tokens on the server; ESP32 NVS contains the raw device token and Wi-Fi configuration. Telegram secrets and Flask signing material must also remain private.

If exposure is suspected, first make printing safe and restrict access to the affected service or host. For a device token, use controlled USB reprovisioning with explicit credential replacement, or remove the affected device after verified backend stop to revoke its credential. Verify authentication after reprovisioning. Revocation does not stop the physical printer. For a Telegram bot token, revoke/regenerate it using Telegram's BotFather, replace the saved token and apply the configuration safely. For an exposed administrator password, change it or use the supported recovery procedure; verify that old sessions no longer authorize access. If signing material, private configuration backups or the Linux account itself may be compromised, treat the host as untrusted until investigated and recover from trusted state. Do not assume a password reset also rotates signing material. Do not simply delete credential files to regain access.

If a secret entered Git or a shared report, rotate/revoke it even if the latest file no longer contains it; old commits, copies and caches may retain it. Review history separately and do not rewrite shared history without coordination. Follow [backup and recovery instructions](docs/installation.md#5-private-configuration-backup-and-recovery) for preserving legitimate configuration.
