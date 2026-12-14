# Contributing to the Community Edition

Thank you for your interest in the Scalable Self-Hosted 3D Printer Fault Detector. This is an independently maintained engineering project for monitoring 3D printers using computer vision, filament sensors and independent monitoring devices. Contributions of all sizes are welcome, subject to the licensing requirements below.

## Ways to contribute

- Report reproducible bugs, propose features or share troubleshooting findings.
- Improve documentation, installation, deployment and configuration instructions.
- Improve server software, the web interface, ESP32-CAM firmware or hardware designs.
- Add regression tests, compatibility reports, performance measurements or experimental findings.

You do not need to write code to make a useful contribution. When sharing results, identify the software version, equipment, test conditions, method and limitations. Distinguish measured observations from assumptions, and share only material you are entitled to distribute.

## Getting help and reporting issues

Start with the [README](README.md), the [beginner user manual](docs/USER_MANUAL.md) or the [troubleshooting guide](docs/troubleshooting/README.md), depending on your question. Search existing issues before opening a new one.

Once the repository is public and its issue tracker is available:

- Use the **Bug report** form for defects, regressions and compatibility problems. Include a minimal reproduction, the affected version, relevant environment and sanitized evidence.
- Use the **Feature request** form to describe a need or use case, expected benefits and possible alternatives.
- Use a blank issue for a focused support question, a documentation discussion or a compatibility or experimental report that does not describe a defect. Explain what you are trying to do, what you have already tried and what remains unclear.
- Report suspected security vulnerabilities privately, following [SECURITY.md](SECURITY.md). Do not post exploit details in public issues or pull requests.

Never submit passwords, administrator credentials, Telegram bot tokens, device authentication tokens, private runtime configuration, personal information or unredacted network diagnostics. Redact logs, screenshots and command output before sharing them.

## Before making changes

Review existing issues and related work, and read the relevant technical documentation. Small corrections, such as a typo or a focused documentation clarification, do not normally need prior technical discussion. Discuss significant changes to architecture, dependencies, security, configuration formats, device communication or supported platforms in an issue before investing substantial implementation effort. Agreement to discuss or review an idea is not a commitment to merge it. The contribution licensing restrictions below apply regardless of the size of the change.

## Development workflow

1. Once the repository is public and external submissions are open, fork it and clone your fork. If you have authorized access before publication, follow the maintainer's instructions instead; do not make a private copy public.
2. Start a focused development branch from the current target branch. The maintainer can confirm the target if it is unclear.
3. Set up the environment using the installation and development instructions linked from the README. The current baseline is Ubuntu 24.04, ROS 2 Jazzy and Python 3.12. Follow the documented Arduino-based workflow for ESP32-CAM firmware and the relevant CAD workflow for hardware changes. Do not assume optional GPU acceleration is required.
4. Implement a focused change, update affected documentation and add or update appropriate tests.
5. Run relevant checks and inspect the resulting diff for unrelated files or sensitive content.
6. Create clear, focused commits and open a pull request against the agreed target branch. Describe the change, rationale, test evidence and remaining limitations.

Use a complete development checkout, rather than a release archive that may omit tests or development sources. From a public fork, the usual Git workflow is to clone the fork, switch to a focused branch, commit the reviewed changes and open a pull request. Use the actual fork URL and agreed target branch; no particular branch naming scheme is mandatory.

### Development references

- [Server installation and environment setup](docs/installation.md) and [ROS server documentation](software/server_ros/README.md)
- [System architecture and regression procedures](docs/m13-architecture.md), [configuration and daily operation](docs/m13-user-guide.md) and [acceptance checks](docs/m13-refinement-acceptance.md)
- [Firmware build and flashing](software/sensor-client/README.md), [device provisioning and authentication](docs/esp32_cam_provisioning_and_authentication.md) and [ESP32 HTTP protocol](docs/protocols/esp32-server-http.md)
- [Hardware assembly](docs/hardware-assembly.md), [electrical design](hardware/Electrical-scheme/README.md) and [mechanical enclosure](hardware/enclosure/README.md)

The repository documentation and existing test instructions are the source of truth for environment setup and test execution. Do not introduce a new toolchain merely to make a contribution.

## Engineering expectations

Respect the established architecture and consult the relevant technical documentation before changing system behavior.

- Maintain modular responsibilities, independent monitoring-device namespaces and correct device-specific associations for faults and telemetry. Preserve the device-first management model.
- Monitor-only operation must remain possible without a physical printer. Do not expand printer-management functionality without prior agreement.
- Preserve fault acknowledgement and reset semantics. A cleared fault must not automatically resume a printer, and ending monitoring must not automatically cancel a physical print.
- Do not introduce automatic network reconfiguration without explicit justification and review. Preserve CPU inference as the default supported installation path; GPU acceleration remains optional.
- Preserve administrator authentication, CSRF protection, device authentication and secure credential handling. Do not bypass these controls to simplify testing or setup.
- Avoid hardcoded deployment-specific addresses and paths, unnecessary dependencies, committed generated artifacts, private runtime configuration and credentials.

Write readable, maintainable code using meaningful names, focused functions and modules, appropriate error handling and comments that explain non-obvious decisions. Follow the conventions already used in the affected component. Keep unrelated refactoring out of the change. Preserve backward compatibility where practical and clearly document breaking changes, configuration migrations and operational consequences. Hardware changes should include the relevant editable design sources and any affected assembly or operating instructions.

## Testing your contribution

Run checks appropriate to the change, using the existing repository test mechanisms and documented commands. Not every contributor needs every test suite or physical device. Report exactly what was tested, the environment, results and what could not be verified. Do not claim a test passed unless you ran it successfully.

| Change | Relevant verification |
| --- | --- |
| Documentation only | Review accuracy, paths, links, examples and consistency; exercise modified instructions where feasible. |
| Python / ROS software | Run affected unit and regression checks and relevant ROS process or integration checks; verify device isolation and monitor-only behavior if affected. |
| Web interface / JavaScript | Run applicable JavaScript, frontend contract and browser-based integration checks; verify relevant UI and backend interactions. |
| Firmware | Compile for the supported target, run applicable firmware checks and test on relevant ESP32-CAM hardware where available. Record board, camera and firmware details. |
| Hardware | Review affected schematics, PCB or enclosure design, interfaces and assembly instructions; verify physical behavior where equipment is available. |
| Installation / deployment | Exercise affected installation regression checks and documented setup paths in a representative environment, including CPU, desktop or headless operation as relevant. |
| Security-sensitive changes | Verify applicable authentication, authorization, CSRF, credential handling and isolation behavior, including negative cases. Coordinate exploitable findings privately. |

### Existing regression commands

Run the following commands from the repository root on the documented Ubuntu/Jazzy development environment, not from Windows Git Bash. Choose the modes relevant to your change; these are not mandatory cumulative checks for every pull request. Before running ROS or M13 tests, review the tests, stop monitoring safely, keep printers idle and ensure no other application is using the test ROS domain (87). Do not use production credentials or configuration for testing.

For the M13 regression runner, prepare the normal installed/built ROS and virtual environment:

```bash
source software/server_ros/launcher/load_environment.sh
M=software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management
# Standard regression:
bash "$M/run_m13_regression.sh"
# Alternatively, pipeline and host C++ checks only:
bash "$M/run_m13_regression.sh" --pipeline
# Alternatively, standard suite plus optional browser checks:
bash "$M/run_m13_regression.sh" --browser
```

The standard suite covers configuration, Flask/API, management, JavaScript, receiver, detection pipeline and host-side C++ checks. The pipeline-only mode omits management, JavaScript and browser suites. All modes require `g++` and a prepared Python/ROS environment; standard and browser modes also require Node.js and the documented Python test dependencies. Browser mode requires Playwright, Jinja2 and Chromium; a separate interpreter can be selected with `BROWSER_PYTHON`. The browser fixtures use simulated responses and disable Chromium sandboxing: run them only against trusted local project sources, never as root. See the [regression procedures](docs/m13-architecture.md#repeatable-regression-commands) for prerequisites and details. Existing ROS package code-quality test files cover copyright, flake8 and pep257; review their applicable checks when changing package code. No new formatter or linter is required by this guide.

For installer unit checks (Python with PyYAML; no ROS, Node.js or browser needed):

```bash
bash software/server_ros/tools/run_installation_regression.sh --unit
```

For isolated live ROS receiver-process checks, first build the current workspace and ensure ROS Jazzy and its workspace virtual environment are available. Run as a normal user:

```bash
bash software/server_ros/tools/run_installation_regression.sh --ros-process
```

Neither mode installs the application or operates physical hardware. The separate installation/reinstall/recovery regression can install packages and create build and virtual environment directories; use only the retained isolated installation and procedure described in the [architecture documentation](docs/m13-architecture.md#installation-and-live-receiver-regression). Fresh-OS and physical acceptance are separate checks.

### Firmware and hardware verification

Compile the production firmware for AI Thinker ESP32-CAM using the pinned [firmware build instructions](software/sensor-client/README.md#firmware-build-profile), either Arduino IDE or the documented Arduino CLI recipe. On Linux, from the repository root:

```bash
arduino-cli version
BUILD_DIR=$(mktemp -d "${TMPDIR:-/tmp}/fd-esp32-build.XXXXXXXX")
arduino-cli compile --profile ai-thinker --build-path "$BUILD_DIR" \
    software/sensor-client/esp32-sensor-client
```

This only compiles and does not flash hardware. Do not commit the generated files. For tachometer logic changes, the [standalone C++ regression](software/sensor-client/README.md#standalone-tachometer-regression) can be run separately:

```bash
TEST_BUILD=$(mktemp -d)
g++ -std=c++11 -Wall -Wextra -pedantic \
    software/sensor-client/tests/test_tachometer_state.cpp \
    -o "$TEST_BUILD/test_tachometer_state" && \
    "$TEST_BUILD/test_tachometer_state"
```

The documented expected output is `17 tachometer checks passed`; update expectations if an intentional test change adds checks. Host tests and successful firmware compilation do not demonstrate physical sensor accuracy, ESP32 timing or printer behavior. For circuit and mechanical changes use the [hardware assembly and inspection instructions](docs/hardware-assembly.md), verify electrical interfaces and power before applying power, and describe actual physical verification separately from design review.

When a change can affect printer control, validate behavior in a controlled environment before using a live printer. Confirm acknowledgement, reset and relevant printer integration behavior without relying on the detector as a safety system. Missing hardware or integration checks must be disclosed; the maintainer may request additional verification before merging. Share sanitized evidence, not secrets or private configuration.

## Commits and pull requests

Use meaningful commit messages consistent with existing repository conventions. Prefer the existing informal `type(scope): description` style (for example, `fix(receiver): handle disconnect` or `docs(community): clarify contribution testing`); a scope is optional and no automated commit-format check is required. Keep commits and pull requests focused on the stated purpose, reference related issues where applicable, explain motivation and implementation, and include relevant testing and known limitations. Update affected documentation and identify breaking changes. Use the pull request template when available. Reviews may request changes or additional tests; a submission may be declined if it does not fit the project or cannot be responsibly maintained.

## Contribution licensing and third-party material

The project's selected licensing structure is component-specific:

| Material | License |
| --- | --- |
| Original project software and firmware | AGPL-3.0-only |
| Original hardware designs | CERN-OHL-S-2.0 |
| Original documentation and experimental media | CC-BY-4.0 |
| Third-party materials | Their respective applicable licenses and notices |

Consult [LICENSING.md](LICENSING.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for applicable licenses, notices and component-level information. These selections remain subject to the project's outstanding compliance review before publication; this guide does not change any license terms or grant additional rights.

The project plans to establish a Contributor License Agreement (CLA) for external copyrightable contributions. The intended approach allows contributors to retain copyright while granting the project appropriate rights, potentially including use in a future commercial edition. The agreement and its acceptance process are not yet finalized. See [CLA.md](CLA.md) for the current agreement status. **External copyrightable contributions must not be merged until the applicable CLA process is established and its requirements are satisfied.** Do not treat a pull request, a Git sign-off or this guide as acceptance of an agreement that is not yet in force. External copyrightable submissions should wait for the maintainer to confirm that the process is open. Bug reports, feature discussions and other participation remain subject to the applicable rights requirements.

Submit only material you have the necessary rights and permissions to provide. Disclose third-party code, images, datasets, trained models, CAD files, documentation, generated material and other assets as applicable. Provide source and provenance, applicable license, required notices or attribution, modifications and any relevant permission or redistribution restrictions. Public availability alone does not establish permission to reuse or redistribute material. Do not include material of uncertain provenance or incompatible licensing; raise the matter before submitting it.

## Community and support expectations

Follow the [Code of Conduct](CODE_OF_CONDUCT.md). The Community Edition is independently maintained; assistance, issue triage, reviews and maintenance are provided on a best-effort basis, without guaranteed response or resolution times. Feature requests may not be implemented and pull requests may not be accepted. Compatibility outside documented and tested environments is not guaranteed. Community participation does not include commercial support or a commitment to future commercial products.

The fault detector is not a certified or safety-rated machine protection system. It does not replace independent printer safety mechanisms, safe operating practices or appropriate supervision. Follow the deployment and security limitations described in the project documentation.
