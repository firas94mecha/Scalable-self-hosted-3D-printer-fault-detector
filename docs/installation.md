# Server installation, first launch and updates

## 1. Requirements and validation baseline

| Component | Baseline |
| --- | --- |
| Operating system | Ubuntu 24.04 LTS, x86-64 |
| ROS | Jazzy (`ros-jazzy-ros-base` requested by installer) |
| Python | System Python 3.12 and project `.venv` with system packages visible |
| Inference | CPU PyTorch environment pinned in [requirements.txt](../software/server_ros/requirements.txt) |
| Device | AI Thinker ESP32-CAM with the [pinned production firmware](../software/sensor-client/README.md) |
| Printer | Optional Marlin serial backend; Mock or monitor-only operation |
| Desktop | Optional graphical Linux session for launcher, Polkit and desktop notifications |
| Network | Internet access for installation; trusted LAN for ESP32 communication |

Use a complete, trusted repository checkout at a stable absolute path, including the ROS interfaces, nodes, local `best.pt` model and frontend assets. The installer does not download a replacement model. The supplied weights must be available locally; provenance, redistribution permission and project-level licensing must be verified before public release. A successful inference test is not a license verification. You need administrative privileges for missing OS packages, but run the installer itself as the intended non-root application owner. Do not move an installed workspace and expect its generated executables or virtual environment to remain valid.

The tested CPU installation used an isolated workspace and private home on an existing Ubuntu 24.04 system. The first-run, backend lifecycle and simulated headless tests passed in that environment. Firmware compilation, flashing and provisioning were tested separately on the workstation. The final isolated checkout installation and workstation two-client validation were reported successful. Optional NVIDIA CUDA deployment was manually validated on the workstation (see section 8). A pristine OS without desktop packages, a combined pristine-server/device installation, actual last-session logout and SSH tunnel access remain unverified. No broader board, OS or printer compatibility is claimed.

## 2. Install

From the repository root, stop any existing monitoring sessions safely, stop the managed backend, close the Web UI, and stop any manually launched Fault Detector ROS nodes. Do not install while a print depends on monitoring. Run commands in a clean Bash terminal without another active ROS workspace or installer.

Inspect prerequisites without changing the machine:

```bash
./install.sh --check --desktop
```

Omit `--desktop` for a headless prerequisite check. Missing packages on a new OS are expected; a check failure is not itself an installation failure. The check also requires the local model and source checkout to be present.

Choose one installation command:

```bash
# Desktop, where ROS APT sources are already available:
./install.sh --desktop

# Desktop, allowing official ROS APT source setup if necessary:
./install.sh --desktop --configure-ros-repo

# Headless, allowing official ROS APT source setup if necessary:
./install.sh --configure-ros-repo
```

`./install.sh` without options performs the CPU installation without desktop integration. The opt-in source flag permits enabling Ubuntu Universe and adding the official ROS APT source as needed. Existing ROS sources are not replaced. Review any sudo/APT prompts. `--system-deps` installs prerequisites only; it is not a complete application installation.

The full installer installs missing OS dependencies, resolves the pinned Python dependencies, builds ROS interfaces and nodes with the project interpreter, checks imports, installed assets and local CPU inference, and initializes or validates the private configuration. With `--desktop`, it also installs the application entry and graphical authorization policy. It does not start the Web UI or monitoring, alter network routing, configure the ESP32 hotspot, change user lingering, or flash devices.

If a serial adapter is inaccessible, inspect `id -nG` and `ls -l /dev/serial/by-id/ /dev/serial/by-path/`. Where the device uses the `dialout` group and your account is not a member, explicitly run `sudo usermod -aG dialout "$USER"` and log out and back in. The installer does not add your user automatically. Do not run monitoring as root or broadly relax serial device permissions.

## 3. First launch

Desktop: open **3D Printer Fault Detector** from the application menu or execute `./software/server_ros/launcher/launch_web_ui.sh` from the repository root. The launcher checks health, reuses a healthy existing Web UI process and opens the browser. Logs are normally in `~/.local/state/fault-detector/web-ui.log`.

Headless or foreground diagnostics:

```bash
bash software/server_ros/launcher/start_web_ui.sh
```

Leave the terminal open while using the foreground Web UI. The web service is bound to `127.0.0.1:5000`; open `http://127.0.0.1:5000/login`. Check it from the server with:

```bash
curl --noproxy '*' -fsS http://127.0.0.1:5000/health
```

On first launch, complete administrator setup. For desktop use, authorize the setup using native Linux authentication and choose password protection. Passwordless operation should be restricted to a trusted single-user environment. For headless setup, use the [terminal authorization procedure](../administrator-security.md#headless-initial-setup). Do not expose the Flask port on the network.

For remote access when SSH is already configured, run this on the client computer (replace the hostname and user):

```bash
ssh -N -L 127.0.0.1:5000:127.0.0.1:5000 user@server
```

Then use `http://127.0.0.1:5000/login` locally. Keep the tunnel running. If local port 5000 is occupied, choose a different local port in the tunnel and browser URL. SSH server setup is outside the installer. Remote tunnel access has not yet been validated in the final physical test matrix.

The Web UI starts independently of the monitoring backend. Start monitoring only when the system is configured and ready. Closing the browser or foreground Web UI does not itself stop an already running backend. Stopping or restarting the backend interrupts monitoring, not physical printer operation.

On a dedicated unattended host, inspect `loginctl show-user "$(id -un)" -p Linger -p State`. With lingering disabled, the user systemd manager may stop when the last login session ends. If appropriate for your host, the administrator can explicitly enable lingering with `sudo loginctl enable-linger "$(id -un)"`. This is a host policy choice, not a requirement silently imposed by the installer, and does not create an automatic monitoring start on reboot.

## 4. Set up a detector

Follow the [firmware flashing guide](../software/sensor-client/README.md), then the [Quick Wizard and operation guide](m13-user-guide.md). No source edits are required for per-device Wi-Fi settings or tokens. The management port (5000) is not the receiver port (8080 by default). Enter the server's reachable LAN address, never its loopback or wildcard address, into the device provisioning form.

## 5. Private configuration, backup and recovery

By default, the private directory is `~/.config/fault-detector/`. Its `web.env` selects the actual configuration, secret and device credential paths. Existing installations may use other paths; preserve them rather than creating replacements. Important persistent data includes `config.yaml`, `secrets.yaml` (when configured), `device_credentials.json` (when provisioned), `admin.json`, `web_security.json` and `web.env`. Some files are only created when their feature is initialized. Do not share these files or paste their contents into issue reports. Runtime snapshots and lock files are not portable configuration backups.

For reference, the bootstrap creates this minimal schema-v2 configuration when there is no existing installation. This is an example, not a file to overwrite an existing configuration with:

```yaml
schema_version: 2
server:
  receiver:
    host: 0.0.0.0
    port: 8080
devices: {}
monitors: {}
printers: {}
```

The Web UI creates actual device and monitor settings on registration. Credentials are stored separately.

Before updating, stop the backend and Web UI and close any provisioning or other configuration-writing tools. Make a private backup of the existing directory and any external files selected by `web.env`, preserving ownership, permissions and path relationships. For example, for the default directory only:

```bash
umask 077
backup=$(mktemp -d "$HOME/fd-config-backup.XXXXXXXX") &&
    cp -a -- "$HOME/.config/fault-detector" "$backup/"
```

Keep backups private and preferably encrypted. This command copies the default directory only; it does not follow external environment paths. Keep the repository revision and dependency profile associated with the backup. Restore only from a trusted matching backup, with processes stopped and original paths and restrictive permissions restored. Do not blindly restore a stale `.ros-runtime` snapshot or owner marker as an active backend. Never regenerate credentials silently to work around an invalid store. If an ESP32 token is lost or replaced, use the supported USB reprovisioning procedure for that device.

## 6. Reinstall or update

Review the target revision and release notes before changing source. Preserve existing work and private configuration. Stop the Web UI, managed backend and manually launched ROS nodes before changing or rebuilding source. Run the same full installation command used previously. A compatible CPU environment is reused; an incompatible or incomplete one is rejected without replacing its packages. This is not a CUDA-to-CPU migration or a general dependency-upgrade utility.

For incomplete environments or a mismatched CMake interpreter cache, follow [the existing recovery procedure](../software/server_ros/README.md#reinstallation-and-interrupted-installation-recovery). Do not delete the configuration directory, blindly remove working virtual environments or use the old system-first `PYTHONPATH` recipe with the new installer. For development, `source software/server_ros/setup.sh` loads the installed environment without building or changing routing.

Relaunch the Web UI, verify health and administrator access, check saved configuration, start the backend and verify a fresh authenticated device heartbeat. Start monitoring explicitly. Firmware updates are separate; use the pinned build and preserve NVS with the same partition layout. Follow the [firmware guide](../software/sensor-client/README.md).

## 7. Troubleshooting and retiring an installation

See the [diagnostic guide and operational limitations](troubleshooting/README.md) for failure isolation and safe recovery.

- Check the installer output for the first failure. Re-run the read-only prerequisite check as appropriate; do not install packages into system Python with pip.
- For a busy serial port use `sudo lsof /dev/ttyUSB0` (substitute the actual port) and close the identified serial monitor or other owner before retrying.
- For a backend failure inspect Dashboard readiness and `journalctl --user -u fault-detector-monitoring.service -n 100 --no-pager`. Check the receiver port and ROS discovery in the same environment. See [ROS discovery troubleshooting](troubleshooting/ros-discovery.md) and the [operation guide](m13-user-guide.md#7-troubleshooting).
- Do not share credentials, private configuration, full request URLs containing tokens or sensitive network information in logs.

To remove desktop integration after stopping monitoring safely, run `./software/server_ros/launcher/uninstall_launcher.sh`. This is not a full data removal or OS package uninstaller. Retain the private configuration until you intentionally decide how to archive or remove it.

## 8. Optional NVIDIA CUDA deployment (manual)

The standard installer remains CPU-only. This optional deployment was tested with Ubuntu 24.04, ROS Jazzy, Python 3.12, RTX 2060, NVIDIA driver 595.112.07, PyTorch 2.14.0+cu130 and Torchvision 0.29.0+cu130. Other hardware, drivers and wheel versions are not validated here. The CUDA wheels supply their runtime; the tested configuration did not require a separate CUDA Toolkit installation. The existing CPU installation and system prerequisites must be functional first. Do not convert a working CPU virtual environment in place.

Stop monitoring safely and stop the backend and Web UI. Commit intended source changes or choose an appropriate committed revision before creating a separate checkout. From the CPU repository root in a clean Bash terminal:

```bash
git status --short --ignore-submodules=all
nvidia-smi
git worktree add --detach "$HOME/fault-detector-gpu-test" HEAD
cd "$HOME/fault-detector-gpu-test/software/server_ros"
/usr/bin/python3 -m venv --system-site-packages .venv
source .venv/bin/activate
unset PYTHONPATH PYTHONHOME PYTHONUSERBASE
export PYTHONNOUSERSITE=1
mkdir -p ../../wheels
python -m pip --isolated download --no-deps --only-binary=:all: \
    --index-url https://download.pytorch.org/whl/cu130 \
    --dest ../../wheels 'torch==2.14.0+cu130' 'torchvision==0.29.0+cu130'
python -m pip --isolated install --only-binary=:all: \
    --index-url https://pypi.org/simple -r requirements.txt ../../wheels/*.whl
python -m pip check
```

Run the steps sequentially and stop on failure. The detached worktree must contain the local model and frontend assets. Keep dependency wheels and generated files out of commits. Use a fresh directory; do not overwrite an existing workspace. The CPU installer is not a CUDA installer and must not be used to repair this environment.

Verify real CUDA computation, not just device discovery:

```bash
python - <<'PY'
import torch
import torchvision
assert torch.cuda.is_available()
print(torch.__version__, torchvision.__version__, torch.version.cuda)
print(torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0))
a = torch.rand((1024, 1024), device='cuda')
b = a @ a
boxes = torch.tensor([[0., 0., 10., 10.]], device='cuda')
scores = torch.tensor([0.9], device='cuda')
print(torchvision.ops.nms(boxes, scores, 0.5))
torch.cuda.synchronize()
print(b.device, 'CUDA computation passed')
PY
```

In a fresh terminal, build the separate ROS workspace using its own interpreter:

```bash
cd "$HOME/fault-detector-gpu-test/software/server_ros"
source /opt/ros/jazzy/setup.bash
source .venv/bin/activate
export PYTHONNOUSERSITE=1
python3 -m colcon build --symlink-install \
    --cmake-args "-DPython3_EXECUTABLE=$(which python3)"
source install/setup.bash
ros2 pkg prefix fault_detector_interfaces
ros2 pkg prefix fault_detector_nodes
head -n 1 "$(ros2 pkg prefix fault_detector_nodes)/lib/fault_detector_nodes/vision_detector"
```

Confirm both prefixes and the executable interpreter refer to the GPU worktree. The separate worktree shares the original user's private configuration and monitoring service name. It is not a second independent running backend. Do not run CPU and GPU backends concurrently, and do not reprovision existing devices just to change inference environments. Keep a private configuration backup before switching.

Ensure the original backend is stopped and the original Web UI has released port 5000. In a fresh terminal:

```bash
cd "$HOME/fault-detector-gpu-test"
source software/server_ros/launcher/load_environment.sh
python3 -c 'import torch; assert torch.cuda.is_available(); print(torch.__version__)'
bash software/server_ros/launcher/start_web_ui.sh
```

Start the backend and explicitly start the monitoring sessions in Dashboard. Production inference uses the model library's device selection; CUDA availability alone does not establish GPU use. Match the vision process PIDs to CUDA allocations:

```bash
pgrep -af '/lib/fault_detector_nodes/vision_detector'
nvidia-smi --query-compute-apps=pid,process_name,used_gpu_memory --format=csv
```

Check live frames and fault detection with supervised tests. Stop the GPU backend and Web UI before returning to the original CPU checkout. In a fresh terminal there, load its environment, confirm `torch.version.cuda is None`, then start its Web UI and backend normally. Do not delete the working CPU environment. See the [performance report](benchmarks/m13-performance.md) for measured trade-offs and limitations.
