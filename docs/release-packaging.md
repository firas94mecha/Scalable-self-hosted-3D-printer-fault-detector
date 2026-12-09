# v1.0.0 release archive specification (maintainer)

**Provisional release contract.** This specifies candidate distribution inputs, not published assets or approval to redistribute. Security clearance (Issue 1), licensing/model/hardware clearance (Issue 2), release candidate validation (Issue 5) and publication (Issue 6) remain separate. Do not publish a server archive without a cleared, trusted local model; the installer requires it and does not fetch another model. Do not substitute arbitrary weights or remove validation to make an incomplete archive install.

## 1. Planned release assets

| Asset | Archive root | Purpose |
| --- | --- | --- |
| `fault-detector-server-v1.0.0.tar.gz` | `fault-detector-server-v1.0.0/` | CPU server install, launcher, optional manual GPU guidance |
| `fault-detector-firmware-v1.0.0.zip` | `fault-detector-firmware-v1.0.0/` | Pinned ESP32 sketch and build documentation |
| `fault-detector-hardware-v1.0.0.zip` | `fault-detector-hardware-v1.0.0/` | Cleared mechanical/electrical design sources, exports and assembly guide |
| `SHA256SUMS.txt` | — | SHA-256 for each released asset |

Use a single reviewed release commit/tag, preserve repository-relative directories inside each archive and use one top-level directory. Do not include `.git`, `.gitmodules` contents/submodule histories, generated build outputs, virtual environments, caches, personal data or raw research files. Preserve executable modes in the server tar archive. The GitHub-generated source ZIP/tarball and full developer checkout are not the curated install distributions. Keep historical research in the repository as separately accessible material. The ordinary installer has no Git metadata dependency; the installer installs the Git OS package, but only the separate developer validator `copy` mode uses `git ls-files`. `check` mode is the normal installation path. Verify this with a truly archive-only install in Issue 5.

## 2. Server archive inputs

Preserve `install.sh` at the archive root and the following under `software/server_ros/`:

- `requirements.txt`, `setup.sh` (environment convenience script).
- `tools/install_application.sh`, `tools/install_cpu_dependencies.sh`, `tools/validate_install_dependencies.py`, `tools/validate_install_ros_build.py`, `tools/validate_private_installation.py`.
- `launcher/bootstrap_local_config.py`, `launcher/install_launcher.sh`, `launcher/uninstall_launcher.sh`, `launcher/launch_web_ui.sh`, `launcher/start_web_ui.sh`, `launcher/load_environment.sh`, `launcher/fault-detector.desktop`, `launcher/fault-detector.svg`. Preserve executable bits for installer and startup scripts. The desktop launcher refers to the source directory via absolute paths.
- `src/fault_detector_interfaces/`: `CMakeLists.txt`, `package.xml`, all `.msg` and `.srv` files, applicable final license.
- `src/fault_detector_nodes/`: `package.xml`, `setup.py`, `setup.cfg`, `resource/fault_detector_nodes`, `launch/launch.py`, all production Python package modules and package initializers under `fault_detector_nodes/` (exclude tests and legacy example config from required runtime set; include examples only if reviewed and wanted).
- `src/fault_detector_nodes/fault_detector_nodes/management/org.faultdetector.admin.policy` (desktop Polkit install reads it directly from source), all `management/web_ui/templates/*.html`, `management/web_ui/static/css/*.css`, `management/web_ui/static/js/*.js`.
- `src/fault_detector_nodes/fault_detector_nodes/vision/best.pt` (**conditional on Issue 2**, mandatory for normal installer and packaged as package data). Include final cleared model provenance and notices; revalidate if the model changes.

The source root and actual build layout are required because Web UI startup runs its Python source directly and ROS is built with `--symlink-install`. Do not distribute a moved prebuilt `.venv` or ROS workspace as a portable installation. The setup script installs model and frontend assets and the launch file; runtime validation checks those files and generated ROS types/entry points. The pinned CPU dependency profile includes explicit CPU Torch/Torchvision wheels; requirements pins direct and selected compatibility dependencies, not every transitive version. Install uses internet/APT and Python package indexes; this is not an offline dependency bundle.

Exclude `vision/test.jpg`, test scripts and regression-only tools from the ordinary server archive unless explicitly reviewed for a separate developer/test package. No runtime credential file, historical image, training dataset or generated cache is required by the normal installation. Test scripts remain in the full repository. A separate developer verification mode may require Git and tests; do not advertise it as an end-user archive command.

## 3. Firmware archive inputs

Include the complete `software/sensor-client/esp32-sensor-client/` sketch tree: `.ino`, `.cpp`, `.h` and `sketch.yaml`, retaining the directory name (Arduino requires the sketch basename). Include the firmware README and final firmware-specific license/notices. Pinned AI Thinker profile: ESP32 core 3.2.0, ArduinoJson 7.4.3, Huge APP, CPU 240 MHz, QIO/80 MHz, no full erase. Dependencies are obtained through Arduino tools, not embedded in the archive. No Wi-Fi credentials, preprovisioned NVS, secret files, generated build output or private device configuration. No binary firmware asset is proposed until independently built/verified and cleared. Standalone tachometer test remains developer-only.

## 4. Hardware archive inputs (conditional)

Use the final reviewed release commit as the hardware candidate baseline, with the revised electrical directory `hardware/Electrical-scheme/`: `hardware/BOM/BOM.xlsx`, `hardware/enclosure/README.md`, approved mechanical design files and STEP/STL exports under `hardware/enclosure/`, electrical schematic/project, approved symbol/footprint/model dependencies, connection drawing if confirmed accurate and final assembly instructions/photographs. Preserve the current camera-block microswitch and button models and button print export, the updated camera and sensor bases, and the separate light-frame assets. Do not restore the superseded LED holder, LED base or alternative camera assembly from older history. The maintainer confirms the sensor-block assembly STEP export is current, required STL files are complete and the updated assembly fits. Retain the source needed to modify the designs according to the final license.

The `.kicad_pcb` is empty: no verified PCB manufacturing archive or Gerbers are available. Exclude the empty board from the candidate hardware package; this does not remove it from the repository. The reference design is hand-wired; the hardware guide records the maintainer's targeted regression pass after GPIO12 lighting control and power/sensor corrections. Independent reproduction remains part of Issue 5. The final approved hardware inventory must distinguish original design files from third-party assets. Do not assume library footprints, models, purchased-component CAD, photos or BOM links are cleared. Remove/replace unresolved assets only through the agreed licensing/hardware workflow; a missing required file is a release blocker, not a reason to silently distribute an incomplete kit.

## 5. Documentation and notices in archives

Include root `README.md`, `docs/installation.md`, `docs/m13-user-guide.md`, `docs/hardware-assembly.md`, `software/sensor-client/README.md`, electrical/enclosure READMEs, `docs/esp32_cam_provisioning_and_authentication.md`, `administrator-security.md`, `docs/desktop-notifications.md`, `docs/preparation-aware-stuck-detection.md`, `docs/troubleshooting/README.md`, `docs/troubleshooting/ros-discovery.md`, and `docs/benchmarks/m13-performance.md` in the relevant archives, with a clear component-specific entry point. Include the server/launcher README in server archive because installer errors refer to its recovery instructions. The small common guide set may be shared across archives to preserve navigation. Include the current protocol/architecture guides if needed for links and diagnostics. Do not bundle historical data solely to satisfy links.

At package assembly, check **every** relative Markdown link in the included guides against the actual extracted archive. For a target intentionally outside the package, either include the approved small document/asset or convert the archive-copy link to the corresponding final public tag permalink (including its anchor). Do not change repository links solely for this purpose. Do not link to a withheld asset as though it were available. Ensure offline installation essentials are inside the server archive; cross-component instructions may point to their separate downloadable packages. Include final applicable license texts, third-party notices and model/hardware provenance material; exact filenames and legal content follow Issue 2. Do not claim existing Apache/Community Edition metadata is final on the current documentation branch. The root README's final licensing section must be reconciled after merging Issue 2.

## 6. Archive integrity and acceptance

Construct only from the reviewed release commit with an explicit allowlist; do not recursively package a live worktree. Check actual files, symlinks, archive member paths and executable modes before publication. Keep private runtime state outside archives. Inspect all package entries and compare the extracted contents to the approved inventory; never include symlinks escaping the archive root or generated installation directories. For firmware and hardware archives use ordinary ZIP entries and a single root. For the server preserve Linux executable modes. Record exact package sizes and selected model hash after packaging, not before.

From the asset directory after the three approved archives have been built, create the integrity list:

```bash
sha256sum fault-detector-server-v1.0.0.tar.gz \
    fault-detector-firmware-v1.0.0.zip \
    fault-detector-hardware-v1.0.0.zip > SHA256SUMS.txt
sha256sum --check SHA256SUMS.txt
```

This is a release-build procedure, not an instruction to publish or create assets during Issue 3. Validate downloads using the [installation guide](installation.md#download-and-extract-the-release). Do not treat checksums alone as proof of authenticity.

Issue 5 must verify a fresh Ubuntu installation from an extracted server tarball without `.git`, firmware compilation from its own ZIP, hardware source/exports against an independently reproduced detector, archive navigation and integrity, desktop and headless workflows, updates and optional VM/GPU paths with appropriately limited claims. Issue 6 confirms the final asset names, release contents, links and publication gates.
