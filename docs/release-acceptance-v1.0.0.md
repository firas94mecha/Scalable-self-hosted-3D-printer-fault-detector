# v1.0.0 release candidate acceptance record

**Issue:** #86 — Release Candidate Installation and Acceptance Testing

**Test period:** 14–15 December 2026

**Status:** Functional acceptance completed as reported by the maintainer; corrected archive verification and final technical sign-off pending. Public redistribution and publication are separate decisions in #87.

## 1. Candidate identity and evidence

| Item | Tested baseline |
| --- | --- |
| Source commit | `cef576d5b5fd5a0689250097ead6e864debc13ab` |
| Previous development baseline | v0.13.0 (`4aa70c054755df11c6a9e4fe5ce6b1866509393b`) |
| Private archive | `fault-detector-v1.0.0.tar.gz` |
| Archive SHA-256 | `f738914f1bebd125f83a51fda8aa8be3f07c8a35a420e0ddb4a21c2ace2bad8e` |
| Model SHA-256 | `fb95ca23b71f4a9ffad6292007609e22ce8fcc35ea2df6a8dc8d2d546954a716` |
| Inventory | 345 regular files; approximately 37.79 MiB compressed; single top-level directory |

The candidate was constructed from committed files with an explicit allowlist. Archive integrity, member path safety, selected assets, executable modes, LF line endings and model hash passed static inspection. Eight relative documentation references were missing, so the complete package has not yet been accepted. The archive hash above identifies the tested private archive, not the final public download.

Changes since v0.13.0 were reviewed for functional impact. The production model and requirements were unchanged. The installer prerequisite mock was aligned with the actual Universe package check in `b731efe0b349704ff64ea818f27cf67574472465`; ROS license metadata and enclosure STL documentation were clarified in the tested commit. Session-controlled ESP32 illumination and the historical Marlin pause-confirmation status interruption received targeted retesting. No general redesign was undertaken.

### Environments

- **ENV-01:** Reference Ubuntu 24.04.4 LTS x86-64 workstation, ROS 2 Jazzy, Python 3.12.3, Threadripper 1920X (12 physical/24 logical CPUs), 62 GiB usable RAM. Used for baseline inventory and historical physical/performance validation.
- **ENV-02:** Windows-host VirtualBox VM, Ubuntu 24.04.5 LTS x86-64; Python 3.12.3 confirmed in the developer virtual environment. Clean Desktop installation and archive-based application testing were reported successful. A separate developer checkout from a private Git bundle was verified at the exact candidate commit; `git fsck --full` completed without errors. A separate ROS workspace and virtual environment were prepared for regression testing. Node.js and Playwright were installed as developer-only dependencies; headless Chromium launch was observed.
- **Headless variant of ENV-02:** Existing Desktop VM with the graphical target stopped, SSH access and user lingering explicitly enabled. No separate pristine Ubuntu Server VM was created. First-time terminal-based administrator authorization was not exercised.
- **Physical test scope:** Maintainer confirmed two physical ESP32-CAM clients, one physical reference Marlin printer and one Mock controller. The exact host for every later physical check was not separately recorded; do not infer physical Marlin USB control in the VM from these results.

### Evidence classification

`PASS (observed)` means supplied console output directly supports the named check. `PASS (reported)` means the maintainer confirmed the test/checklist passed, without a complete retained test log in this record. `Partial` means only some acceptance conditions were verified. `Not tested` is not a pass. Historical results retain their original scope. The following grouped records summarize the procedures and actual outcomes; raw logs, exact per-case timestamps and some environment details were not supplied. They are not independent certification.

## 2. Acceptance matrix

All rows refer to the tested source commit or archive above unless explicitly identified as historical. The expected result is the successful outcome of the procedure in the third column; the fourth column gives the actual result and evidence limitations.

| ID | Objective / environment | Procedure and expected result | Actual result / status |
| --- | --- | --- | --- |
| RC-01 | Candidate identity | Check clean Git status, commit, remote synchronization and bundle integrity | PASS (observed/reported): candidate hash and clean developer checkout observed; bundle integrity observed; remote synchronization reported. |
| RC-02 | Required assets | Inspect committed allowlist, model, sources, documentation and permissions | Partial: runtime inventory/static checks passed; eight documentation references require correction and final clearance remains pending. |
| RC-03 | Archive-only installation / ENV-02 | Extract verified combined archive without `.git`; run normal installer | PASS (reported). |
| RC-04 | Fresh OS installation / ENV-02 | Install on clean Ubuntu Desktop VM | PASS (reported) for Desktop; fresh Ubuntu Server not tested. |
| RC-05 | Dependency installation / ENV-02 | Run installer with documented flags; pinned CPU environment and ROS prerequisites resolve | PASS (reported). |
| RC-06 | CPU inference / ENV-02 | Complete installer inference validation and first-run readiness | PASS (reported). |
| RC-07 | ROS build / ENV-02 | Build interfaces/nodes and validate runtime imports/assets | PASS (reported); developer checkout `rclpy` import observed. |
| RC-08 | Launcher / ENV-02 | Launch installed desktop entry | PASS (reported). |
| RC-09 | Administrator / ENV-02 | Configure protected administrator and log in | PASS (reported); first-time headless setup not tested. |
| RC-10 | First run / ENV-02 | Configure detector, start backend and monitor with fresh data | PASS (reported). |
| RC-11 | Firmware compile | Compile full packaged AI Thinker sketch with pinned profile | PASS (reported). |
| RC-12 | Physical upload and USB provisioning | Flash reference board, register/provision and verify communication | PASS (reported). |
| RC-13 | Authentication and device persistence | Verify authenticated communication and retained configuration | PASS (reported). |
| RC-14 | Same-version reinstall / ENV-02 | Stop processes; rerun installer; verify six persistent files, login, configuration and device reconnection; start monitoring | PASS (reported), after an Invalid CSRF token error was operationally resolved. Exact recovery action/root cause and checksum output not supplied. |
| RC-15 | Local backup/recovery / ENV-02 | Back up six persistent files, move original directory aside, restore, compare contents/permissions/ownership and verify monitoring | PASS (reported). File inventory observed; final checksum/permission logs not supplied. Complete disk-loss recovery not tested. |
| RC-16 | Upgrade from v0.13.0 | Install earlier version and migrate to candidate | Not tested — accepted limitation for first public release. |
| RC-17 | Headless operation / ENV-02 variant | Stop graphical environment; omit `--desktop`; start foreground Web UI, tunnel from Windows, authenticate and monitor | PASS (reported). Existing Desktop OS and administrator reused; not a fresh Server install. |
| RC-18 | Last logout / ENV-02 variant | Enable user lingering, close all login sessions, reconnect and verify backend/monitoring | PASS (reported) with partial console evidence: active service, PID 15253, invocation ID `efb0b558129043acadde09e482278d26`, activation 11:08:03 UTC, reconnection observation 11:10:57 UTC, zero recorded restarts, lingering enabled and one new session on 15 December. Pre-logout identity and logind interval were not supplied; continuous frame delivery was not measured. |
| RC-19 | Application/browser regression / ENV-02 developer checkout | Run `management/run_m13_regression.sh --browser` (full repository path below) | PASS (reported); historical expectation 45 groups, exact final count/exit code not supplied. |
| RC-20 | Installer regression / ENV-02 developer checkout | Run `tools/run_installation_regression.sh --unit` | PASS (reported); historical expectation 3 suites, exact final count/exit code not supplied. Earlier corrected mock run passed 3/3. |
| RC-21 | Live ROS regression / ENV-02 developer checkout | Run `tools/run_installation_regression.sh --ros-process` | PASS (reported); historical expectation 2 suites, exact final count/exit code not supplied. |
| RC-22 | Physical sensors/faults | Exercise normal operation, frames, telemetry, runout, tangle, stall, camera movement, spaghetti and all three alarm channels with safe simulations | PASS (reported); not a measured detection-accuracy study. |
| RC-23 | Fault lifecycle | Acknowledge/reset from Web UI/Telegram, retain underlying fault until corrected, verify rediscovery and no automatic resume | PASS (reported); physical printer safety covered separately. |
| RC-24 | Physical Marlin control | Supervised SD-card print: fault pauses, ack/reset do not resume, explicit resume only, unresolved fault detected again; verify status during pause confirmation | PASS (reported); eight checks. Earlier temporary status interruption not reproduced, not proven impossible. |
| RC-25 | Monitoring lifecycle safety | End/start monitoring and stop/restart backend during printing and while paused; verify physical print is never unintentionally canceled/resumed | PASS (reported); eight checks. |
| RC-26 | Concurrent client isolation | Two physical detectors, one physical Marlin plus one Mock; independent data, faults, alarms, reconnect and session lifecycle | PASS (reported); 15 checks. Two physical printers not tested. |
| RC-27 | Performance evidence review | Assess unchanged model/requirements and historical CPU/CUDA evidence | PASS — historical evidence retained; see section 4. |
| RC-28 | Additional performance testing | Repeat only if functional changes, dependency differences or regression findings warrant it | Not repeated — no reported functional regression requiring full rerun; historical evidence only. |
| RC-29 | Redistribution eligibility | Review required model, third-party and hardware assets before publication | Pending — final decision in #87; no legal clearance implied. |
| RC-30 | Final technical review | Commit documentation fixes; rebuild private archive; verify contents, integrity, links and runtime equivalence; complete sign-off | Pending. |

### Regression commands (developer checkout only)

Run from the root of the complete verified checkout, with its installed virtual environment and ROS overlay available, no active production monitoring process and developer browser prerequisites installed:

```bash
bash software/server_ros/src/fault_detector_nodes/fault_detector_nodes/management/run_m13_regression.sh --browser
bash software/server_ros/tools/run_installation_regression.sh --unit
bash software/server_ros/tools/run_installation_regression.sh --ros-process
```

Record each final summary and exit code separately in future runs. These are not end-user archive installation steps.

## 3. Targeted illumination regression

All nine cases below were reported passed. The two-client case was confirmed in the overall firmware checklist; its precise environment was not separately logged.

| ID | Procedure | Expected / reported outcome |
| --- | --- | --- |
| FW-01 | Power on | Illumination off during initialization |
| FW-02 | Connect with monitoring inactive | Off |
| FW-03 | Start monitoring | On |
| FW-04 | Trigger fault | On while monitoring active |
| FW-05 | Acknowledge/reset | On while monitoring active |
| FW-06 | End monitoring | Off |
| FW-07 | Interrupt Wi-Fi without powering board off | Off on detected disconnection |
| FW-08 | Restore Wi-Fi with server monitoring active | Follows server session; on |
| FW-09 | Start/stop two clients independently | Each LED follows only its own session |

## 4. Historical performance evidence (5 December 2026)

See [M13 performance validation](benchmarks/m13-performance.md). The measured model hash matches the tested candidate; production requirements were unchanged. No additional full benchmark was deemed necessary after reported functional and concurrent-client passes. These are historical results from the reference workstation, not new release measurements or VM performance claims.

| Metric | Preliminary CPU endurance | Intended CPU configuration | CUDA configuration |
| --- | ---: | ---: | ---: |
| Duration | 60 min | 15 min | 15 min |
| Resource samples | 121 | 31 | 31 |
| Mean CPU (% of one logical CPU) | 25.68 | 26.76 | 6.44 |
| Mean host memory (MiB) | 1363.91 | 1345.40 | 2785.63 |
| Service invocation changes | 0 | 0 | 0 |

The endurance run did not establish uninterrupted delivery from both clients. Historical GPU measurements are workstation-specific; the normal installer remains CPU-only. No minimum hardware specification, maximum device count or model accuracy guarantee follows from these data.

## 5. Findings and disposition

| Finding | Disposition |
| --- | --- |
| F-016 — Installer regression mock outdated | Corrected and tested; included in candidate. |
| F-017 — ROS license metadata scope | Clarified in tested candidate; not a legal determination. |
| F-012 — Historical Marlin status interruption | Not reproduced in targeted reported retest; retain historical observation. |
| F-018 — Session-controlled illumination changes | FW-01–09 reported passed. |
| F-020 — Invalid CSRF token after reinstall | Operationally recovered; exact step/root cause not established. Refresh/relogin guidance added; do not disable CSRF. Retain as non-blocking observation unless reproducible. |
| F-013 — Separate-archive documentation | Corrected to combined archive in documentation update; verify actual final package. |
| F-019 — Eight missing relative references | Pending final package verification: include reviewed `docs/release-packaging.md`, `docs/m13-refinement-acceptance.md`, `docs/ai/evaluation/`, `docs/ai/training/` or resolve links explicitly. |
| F-002/F-004/F-005/F-006/F-014 — Validation boundaries | Desktop clean install and scoped headless/logout passed; native pristine Server, first-time headless setup, prior-version upgrades, independent hardware reproduction untested. |
| F-007/F-008/F-009 — Redistribution questions | Model/dataset provenance, Ultralytics corresponding-source obligations, hardware design asset provenance and historical source snapshot eligibility remain for #87. |

The evidence supports technical acceptance within the stated scope, subject to final corrected archive verification. It does not establish support for Klipper, host-streamed print jobs, other ESP32 board families, simultaneous control of two physical printers, every VM/network configuration or complete disk-loss recovery. This is not a safety-rated printer interlock.

## 6. Final verification record (complete before closing #86)

- [ ] Documentation correction commit recorded: pending.
- [ ] Corrected private combined archive built from exact reviewed commit: pending.
- [ ] Final file count, size, archive SHA-256 and model SHA-256 recorded: pending.
- [ ] All required assets, links/images, executable modes, line endings and archive path safety verified: pending.
- [ ] Runtime files compared with tested baseline; targeted retest if changed: pending.
- [ ] Technical sign-off recorded with limitations: pending.

Final public asset eligibility, public repository visibility, tag and GitHub release remain outside #86 and must be decided in #87. See [release packaging](release-packaging.md) and [installation](installation.md).
