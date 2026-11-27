# Administrator Security

## Overview

The Fault Detector provides a single-administrator security system for its localhost management interface. Password protection is optional, and no username or external authentication service is required.

## Initial Setup

On the first application launch, the administrator chooses between password-protected and passwordless operation.

Initial setup requires native Linux authentication through Polkit. No manual password-hash generation, signing-key generation or setup-token entry is required when graphical authentication is available.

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

Execute the command as the installation owner, with the project virtual environment activated, from the management directory.

## Graphical Authentication Installation

Install the launcher with graphical authentication support:

```bash
./install_launcher.sh --with-polkit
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
