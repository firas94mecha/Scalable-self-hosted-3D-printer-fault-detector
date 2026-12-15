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

Use a complete, trusted server release tree or development checkout at a stable absolute path, including the ROS interfaces, nodes, local `best.pt` model and frontend assets. The installer does not download a replacement model. The supplied weights must be available locally; provenance, redistribution permission and project-level licensing must be verified before public release. A successful inference test is not a license verification. You need administrative privileges for missing OS packages, but run the installer itself as the intended non-root application owner. Do not move an installed workspace and expect its generated executables or virtual environment to remain valid.

The maintainer validated the combined v1.0.0 candidate archive on a fresh Ubuntu 24.04.5 LTS Desktop VM hosted on Windows/VirtualBox, including installation, first launch, firmware compilation/upload, USB provisioning and authenticated monitoring. Same-version reinstallation and local backup/recovery passed. Headless installer execution, remote Web UI access through an SSH tunnel and monitoring after the last SSH logout with lingering enabled passed on that existing Desktop VM with its graphical environment stopped. Application, installation and live ROS regressions and physical two-client tests passed by maintainer confirmation. Fresh Ubuntu Server installation, first-time headless administrator authorization, cross-version upgrades and independent hardware reproduction remain unvalidated. Optional NVIDIA CUDA was manually validated on the reference workstation during development (section 8). See the [acceptance record](release-acceptance-v1.0.0.md) for evidence and limits. No broader board, OS or printer compatibility is claimed.

### Reference hardware and compatibility

The [benchmark report](benchmarks/m13-performance.md) records two clients on a Ryzen Threadripper 1920X (12 cores / 24 logical CPUs, 62 GiB usable RAM) and optional RTX 2060 (6 GiB VRAM). It measures the monitoring service, not the complete OS, browser or installation footprint. No minimum CPU, RAM, disk size, GPU or maximum client count has been established. Allow space for the OS, APT downloads, Python wheels, `.venv`, ROS build outputs and retained temporary validation directories (including `/tmp`). Check available space with `df -h "$HOME" /tmp` and monitor it during installation.

Use the AI Thinker ESP32-CAM with PSRAM and the project's OV2640 camera / filament sensor hardware; see [hardware assembly](hardware-assembly.md). Each device needs a stable power supply and access to a trusted 2.4 GHz Wi-Fi network. A compatible USB serial adapter with 3.3 V logic is needed for firmware flashing and provisioning; printer USB serial is optional. The reference physical printer is a Creality Ender 3 V2 with MRiscoC Marlin 2.1.3 (`Ender3V2-422-MM`), 250000 baud, printer-managed SD-card jobs. One physical printer plus a Mock controller was used for two-client tests; two simultaneous physical printers, host-streamed jobs, Klipper, other OS/CPU architectures and other board models have not been established as supported. Verify your actual firmware behavior before relying on pause control. Monitor-only operation is available without a physical printer connection.

<a id="windows-host-ubuntu-virtual-machine-unvalidated"></a>

### Windows host: Ubuntu virtual machine

Windows is not a native application target. The following reference procedure uses Oracle VirtualBox on a compatible x86-64 Windows host with an Ubuntu 24.04 Desktop guest. The combined candidate installation and detector workflow passed maintainer testing on Ubuntu 24.04.5 LTS. Native Ubuntu remains the reference baseline; this does not establish support for every VM host, USB adapter or network configuration, or physical Marlin control through VM USB passthrough. Verify your complete workflow before relying on monitoring.

1. In Windows Task Manager → Performance → CPU, check whether virtualization is enabled. If not, consult your PC manufacturer's UEFI/BIOS instructions for Intel VT-x or AMD-V. Do not disable host security features merely to make virtualization work; consult the hypervisor documentation if host virtualization conflicts occur.
2. Download the Windows host installer from [VirtualBox Downloads](https://www.virtualbox.org/wiki/Downloads). Install it using a trusted administrator account, including its networking and USB support. Accept only expected vendor-signed drivers. Refer to the [VirtualBox manual](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/working-with-vms.html) for version-specific menus and requirements.
3. Download the Ubuntu **24.04 LTS Desktop AMD64 ISO** from [Ubuntu 24.04 releases](https://releases.ubuntu.com/releases/24.04/) (not ARM64, not a newer Ubuntu series). Obtain `SHA256SUMS` from the same official release directory. In Windows PowerShell, run `Get-FileHash -Algorithm SHA256 .\YOUR-UBUNTU-ISO.iso` from the download directory, replacing the name with the actual ISO. Compare with the corresponding entry; stop on mismatch. Follow [Ubuntu's signed checksum verification guide](https://ubuntu.com/tutorials/how-to-verify-ubuntu) for authenticity verification.
4. Open VirtualBox, choose **New**, name the VM (e.g. Fault Detector Ubuntu), select the ISO, and choose Linux / Ubuntu (64-bit). If offered, skip unattended installation to follow Ubuntu's installer interactively. As a provisional starting configuration allocate 4 virtual CPUs, 8 GiB RAM and a dynamically allocated 60 GiB virtual disk, provided the host has enough remaining resources. These are suggestions, not tested minimum requirements. Use a virtual disk on a local drive with adequate real free space; a dynamic disk can grow to its limit.
5. Start the VM and install Ubuntu. Select the VM's virtual disk only; do not attach a physical host disk to the VM. Create a normal user with administrative privileges, install updates, restart the guest and eject the ISO if asked. Open Terminal inside Ubuntu and check:

   ```bash
   cat /etc/os-release
   uname -m
   python3 --version
   df -h "$HOME" /tmp
   ```

   Expect Ubuntu 24.04, `x86_64` and Python 3.12. Use the guest's own filesystem for the application; do not install into a Windows shared folder.
6. With the VM powered off, open Settings → Network → Adapter 1, enable it, choose **Bridged Adapter** and select the physical interface connected to the trusted network. Wired Ethernet is preferable where possible. The ESP32 must be able to reach the guest's LAN IP, not the Windows host IP or a NAT-only private guest address. Wi-Fi bridging, access-point client isolation and enterprise network policies can prevent reachability. If bridging is unavailable, use native Ubuntu or obtain a verified isolated networking arrangement; do not expose the receiver through a public port forward. See [VirtualBox networking](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/networkingdetails.html).
7. Under Settings → USB enable an appropriate virtual USB controller. If your installed VirtualBox version requires additional USB support, consult its manual and applicable licensing before installing any extension. Start Ubuntu, close Windows serial tools, connect the adapter and select the physically identified device under the VM's Devices → USB menu. It must appear in Ubuntu, not be simultaneously in use by Windows. Attach the ESP32 programmer and Marlin adapter one at a time for initial identification. Avoid broad USB filters that can capture the wrong identical adapter. Recheck attachment after reconnecting/rebooting.
8. In Ubuntu Terminal check `ip -4 -br addr`, internet access, `lsusb`, `ls -l /dev/serial/by-id/ /dev/serial/by-path/` and `id -nG`. Follow the serial-permission instructions in section 2 if needed. Flash the firmware inside Ubuntu or on another compatible host, but attach the programmer to Ubuntu for Web UI provisioning. Confirm the guest receiver is reachable from the ESP32 network after backend startup (see networking below).
9. Download the combined project archive inside Ubuntu and follow the normal desktop installation below. Open the Web UI inside the guest, not at Windows localhost. Perform setup and supervised hardware acceptance before using the VM for monitoring.

Keep Windows and the guest powered and awake during monitoring; host sleep, guest pause, snapshots/restores, USB detachment or host updates/reboots can interrupt protection. Stop monitoring safely before shutting down or suspending. A normal VirtualBox virtual graphics adapter does not provide the validated NVIDIA CUDA inference environment: use CPU inference. Do not treat VM snapshots as a replacement for a private configuration backup. Headless/remote operation was tested with the existing Ubuntu Desktop guest in non-graphical mode; a fresh Ubuntu Server guest was not tested.

### Download and extract the release

**Release preparation:** the single combined archive described here was exercised privately during release candidate acceptance. The final asset and checksum must be confirmed at publication; this document does not authorize redistribution. See [release packaging](release-packaging.md).

From [GitHub Releases](https://github.com/firas94mecha/Scalable-self-hosted-3D-printer-fault-detector/releases), when available, download `fault-detector-v1.0.0.tar.gz`. It contains the server, firmware, hardware and documentation. Do not use the automatically generated GitHub source archive if you want to avoid downloading historical research files. Compare the entire SHA-256 with the official release page; a separate checksum file is not required when the hash is published there. A checksum verifies integrity against the published value, not publisher authenticity by itself. Do not use untrusted weights or packages.

```bash
cd "$HOME/Downloads"
sha256sum fault-detector-v1.0.0.tar.gz
```

Stop if the value differs or no official checksum is available. Verify archive integrity and inspect the contents:

```bash
gzip -t fault-detector-v1.0.0.tar.gz && tar -tzf fault-detector-v1.0.0.tar.gz
```

Confirm that inspection succeeds and all members belong to the single top-level `fault-detector-v1.0.0/` directory. Extract to a new stable location on Ubuntu's own filesystem:

```bash
mkdir -p "$HOME/Applications"
if [ ! -e "$HOME/Applications/fault-detector-v1.0.0" ] &&
   [ ! -L "$HOME/Applications/fault-detector-v1.0.0" ]; then
    tar -xzf fault-detector-v1.0.0.tar.gz -C "$HOME/Applications"
else
    echo 'Destination already exists; choose a different directory.'
fi
```

After successful extraction, open a fresh terminal:

```bash
cd "$HOME/Applications/fault-detector-v1.0.0"
ls -l install.sh
```

Keep this absolute path stable after installation. The `hardware/` and `software/sensor-client/` trees are already included; do not extract separate archives. See the [illustrated user manual](USER_MANUAL.md) for assembly and first-time setup. For developer work only, clone the full repository at the desired revision. The normal installer has no Git metadata dependency; the separate developer validator's `copy` mode uses `git ls-files`. Archive-only installation passed candidate acceptance.

## 2. Install

From the repository root, stop any existing monitoring sessions safely, stop the managed backend, close the Web UI, and stop any manually launched Fault Detector ROS nodes. Do not install while a print depends on monitoring. Run commands in a clean Bash terminal without another active ROS workspace or installer.

Inspect prerequisites without changing the machine:

```bash
./install.sh --check --desktop
```

Omit `--desktop` for a headless prerequisite check. Missing packages on a new OS are expected; a check failure is not itself an installation failure. The check also requires the local model and source tree to be present.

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

The full installer installs missing OS dependencies, resolves the pinned Python dependencies, builds ROS interfaces and nodes with the project interpreter, checks imports, installed assets and local CPU inference, and initializes or validates the private configuration. With `--desktop`, it also installs the application entry and graphical authorization policy. It does not start the Web UI or monitoring, alter network routing, configure the ESP32 hotspot, change user lingering, or flash devices. A successful full install prints `PASS: application installation completed. No application or monitoring session started.` It also reports the retained temporary installation validation directory. Review the first failure if the installer exits nonzero; do not interpret a partial build as success.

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

Then use `http://127.0.0.1:5000/login` locally. Keep the tunnel running. If local port 5000 is occupied, choose a different local port in the tunnel and browser URL. SSH server setup is outside the installer. Remote tunnel access was validated on the existing Ubuntu Desktop VM with its graphical environment stopped. First-time terminal-based administrator authorization was not exercised in that environment.

The Web UI starts independently of the monitoring backend. Start monitoring only when the system is configured and ready. Closing the browser or foreground Web UI does not itself stop an already running backend. Stopping or restarting the backend interrupts monitoring, not physical printer operation.

On a dedicated unattended host, inspect `loginctl show-user "$(id -un)" -p Linger -p State`. With lingering disabled, the user systemd manager may stop when the last login session ends. If appropriate for your host, the administrator can explicitly enable lingering with `sudo loginctl enable-linger "$(id -un)"`. This is a host policy choice, not a requirement silently imposed by the installer, and does not create an automatic monitoring start on reboot. Last-SSH-session logout with lingering enabled was tested successfully by the maintainer; service activity was observed on reconnection, but continuous frame delivery throughout the disconnected interval was not measured. The foreground Web UI may need to be relaunched.

### Network preparation

Use a trusted isolated LAN. The server requires internet access during dependency installation; Telegram also requires internet during use. The management Web UI listens only on `127.0.0.1:5000`. The receiver defaults to `0.0.0.0:8080` (all local IPv4 interfaces), not the browser port. Device HTTP bearer authentication is not TLS. Do not forward either service to the internet. Prefer firewall rules limited to the intended detector subnet/interface and receiver TCP port; do not disable the firewall. Local ROS discovery is separate from ESP32 HTTP.

- **Router-based:** join the detector to a trusted 2.4 GHz SSID on the same reachable LAN as the Ubuntu server. The server may use Ethernet or Wi-Fi. Avoid guest-network isolation; reserve the server's IP through the router if practical. Router-specific behavior is not a blanket compatibility claim.
- **Dedicated Ubuntu hotspot:** in Ubuntu desktop network settings, enable a Wi-Fi hotspot using a compatible adapter, a secured 2.4 GHz SSID and password. Keep a separate Ethernet or other working uplink if internet access is required. This is manual configuration outside the installer. Adapter capabilities and concurrent Wi-Fi client/hotspot support vary. Use `ip -4 -br addr` to identify the actual hotspot IP, not an assumed `10.42.0.1`.
- **Firewall / verification:** with the backend running, use `ss -ltnp` to check the listening receiver port and `curl --noproxy '*' -fsS http://127.0.0.1:8080/health` on the server (substitute the actual bind address and port). From another trusted host on the detector network check the same `/health` endpoint using the server LAN IP. A response establishes network reachability, not authentication or monitoring readiness. Confirm a fresh authenticated heartbeat in the Web UI after provisioning. If the server address changes, reprovision affected devices.

VPNs can block LAN access. Prefer the VPN's trusted-LAN/split-tunnel controls. Use the [optional routing workaround and reversal](troubleshooting/README.md#vpn-interference-with-the-esp32-local-network) only for the actual affected subnet. For ROS readiness after network changes see [ROS discovery troubleshooting](troubleshooting/ros-discovery.md). The installer does not configure networks.

## 4. Set up a detector

Build and verify the detector using the [hardware assembly notes](hardware-assembly.md). Follow the [firmware flashing guide](../software/sensor-client/README.md), then the [Quick Wizard and operation guide](m13-user-guide.md). No source edits are required for per-device Wi-Fi settings or tokens. The management port (5000) is not the receiver port (8080 by default). Enter the server's reachable LAN address, never its loopback or wildcard address, into the device provisioning form.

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

Keep backups private and preferably encrypted. Local restoration of all six initialized persistent files, including permissions and ownership, and subsequent monitoring passed maintainer acceptance. Complete disk-loss recovery and migration to another Linux account were not tested. This command copies the default directory only; it does not follow external environment paths. Keep the repository revision and dependency profile associated with the backup. Restore only from a trusted matching backup, with processes stopped and original paths and restrictive permissions restored. Do not blindly restore a stale `.ros-runtime` snapshot or owner marker as an active backend. Never regenerate credentials silently to work around an invalid store. If an ESP32 token is lost or replaced, use the supported USB reprovisioning procedure for that device.

## 6. Reinstall or update

Review the target revision and release notes before changing source. Preserve existing work and private configuration. Stop the Web UI, managed backend and manually launched ROS nodes before changing or rebuilding source. Run the same full installation command used previously. A compatible CPU environment is reused; an incompatible or incomplete one is rejected without replacing its packages. This is not a CUDA-to-CPU migration or a general dependency-upgrade utility.

For incomplete environments or a mismatched CMake interpreter cache, follow [the existing recovery procedure](../software/server_ros/README.md#reinstallation-and-interrupted-installation-recovery). Do not delete the configuration directory, blindly remove working virtual environments or use the old system-first `PYTHONPATH` recipe with the new installer. For development, `source software/server_ros/setup.sh` loads the installed environment without building or changing routing.

Relaunch the Web UI, verify health and administrator access, check saved configuration, start the backend and verify a fresh authenticated device heartbeat. Start monitoring explicitly. Firmware updates are separate; use the pinned build and preserve NVS with the same partition layout. Follow the [firmware guide](../software/sensor-client/README.md).

### Updating a release-archive installation

Back up the private configuration and record the working release revision before changing anything. Stop all monitoring sessions, the managed backend, any manual ROS launch and the Web UI; verify shutdown. Download and verify the replacement release into a new stable directory. Do not unpack over a live workspace, move `.venv`, `build`, `install` or `log` between paths, or copy runtime snapshots. Run the new release's installer at its final path; it normally preserves the existing private configuration and reinstalls the desktop entry to the new path. Review schema/dependency compatibility in the target release notes first. The default private directory is shared by installations under the same Linux user, so never run them concurrently.

Verify the new Web UI, saved devices, authenticated connectivity and controlled monitoring before retiring the old directory. Keep the old source and private backup until acceptance is complete. Rollback requires stopping the new instance, restoring a compatible private backup if needed, and relaunching the old installation from its original path; reinstall desktop integration from that path if necessary. Neither archive update nor rollback is an automated feature. Same-version reinstallation and local backup/recovery were validated. Upgrades from v0.13.0 or other earlier development versions and cross-version rollback have not been validated.

## 7. Troubleshooting and retiring an installation

See the [diagnostic guide and operational limitations](troubleshooting/README.md) for failure isolation and safe recovery.

- Check the installer output for the first failure. Re-run the read-only prerequisite check as appropriate; do not install packages into system Python with pip.
- For a busy serial port use `sudo lsof /dev/ttyUSB0` (substitute the actual port) and close the identified serial monitor or other owner before retrying.
- For a backend failure inspect Dashboard readiness and `journalctl --user -u fault-detector-monitoring.service -n 100 --no-pager`. Check the receiver port and ROS discovery in the same environment. See [ROS discovery troubleshooting](troubleshooting/ros-discovery.md) and the [operation guide](m13-user-guide.md#7-troubleshooting).
- Do not share credentials, private configuration, full request URLs containing tokens or sensitive network information in logs.

To remove desktop integration after stopping monitoring safely, run `./software/server_ros/launcher/uninstall_launcher.sh`. This is not a full data removal or OS package uninstaller. Retain the private configuration until you intentionally decide how to archive or remove it. The monitoring unit is transient, not an installed boot service; use Dashboard Stop and verify shutdown (or `systemctl --user stop fault-detector-monitoring.service` after confirming ownership and making printing safe). Close the verified Web UI process; stopping the browser alone is insufficient. The optional `uninstall_launcher.sh --remove-polkit` also removes the system-wide authorization policy and may affect other installations. There is no full uninstaller: after safe shutdown and backup, manually retire the selected source/build directory and any intentionally retired private state; do not remove shared OS/ROS packages or another installation's credentials. Review the actual paths and do not delete data as a troubleshooting shortcut.

## 8. Optional NVIDIA CUDA deployment (manual)

The standard installer remains CPU-only. This optional deployment was tested with Ubuntu 24.04, ROS Jazzy, Python 3.12, RTX 2060, NVIDIA driver 595.112.07, PyTorch 2.14.0+cu130 and Torchvision 0.29.0+cu130. Other hardware, drivers and wheel versions are not validated here. The CUDA wheels supply their runtime; the tested configuration did not require a separate CUDA Toolkit installation. The existing CPU installation and system prerequisites must be functional first. Do not convert a working CPU virtual environment in place.

Stop monitoring safely and stop the backend and Web UI. For a developer checkout, commit intended source changes or choose an appropriate committed revision before creating a separate worktree. For an archive installation, instead extract the same verified release into a new unused directory named `$HOME/fault-detector-gpu-test` (preserve the internal layout and exclude generated build directories). The archive-based GPU path is proposed and unvalidated. Do not run `git worktree` on an archive. From the CPU repository root in a clean Bash terminal, use the Git commands below only for a developer checkout:

```bash
nvidia-smi
# Developer checkout only (skip both git commands for a separately extracted archive):
git status --short --ignore-submodules=all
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

Run the steps sequentially and stop on failure. The separate source tree must contain the local model and frontend assets. Keep dependency wheels and generated files out of commits. Use a fresh directory; do not overwrite an existing workspace. The CPU installer is not a CUDA installer and must not be used to repair this environment.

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

Confirm both prefixes and the executable interpreter refer to the GPU source tree. The separate source tree shares the original user's private configuration and monitoring service name. It is not a second independent running backend. Do not run CPU and GPU backends concurrently, and do not reprovision existing devices just to change inference environments. Keep a private configuration backup before switching.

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

Check live frames and fault detection with supervised tests. Stop the GPU backend and Web UI before returning to the original CPU installation. In a fresh terminal there, load its environment, confirm `torch.version.cuda is None`, then start its Web UI and backend normally. Do not delete the working CPU environment. See the [performance report](benchmarks/m13-performance.md) for measured trade-offs and limitations.
