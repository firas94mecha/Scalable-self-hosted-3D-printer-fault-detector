# M13 — Web UI refinement: final acceptance record

> Historical acceptance record: the current wizard has five steps, not six. Refer to the current [operation guide](m13-user-guide.md) for the release workflow. The historical test matrix below is preserved; final release acceptance belongs to Issue 5.

**Status:** implementation and incremental local acceptance complete through Stage 6; final regression and hardware sign-off pending. This record is for the Web UI refinement issue, not a new claim of full milestone certification.

## Cumulative automated verification

The test baseline was reconstructed from the supplied original management ZIP plus the accepted replacement packages through Stage 6 (in chronological order, including the Dashboard refresh and provisioning simplification fixes). No live checkout or hardware was available to the reviewer.

| Suite | Passed in review environment |
| --- | ---: |
| Schema-v2 ConfigManager (actual module, isolated package initializer) | 122 |
| Saved/applied lifecycle | 7 |
| Frontend contracts | 9 |
| Monitoring confirmation route/adapter extraction | 7 |
| Printer configuration | 8 |
| USB discovery | 5 |
| Marlin serial verification (mocked serial) | 8 |
| ESP32 serial provisioning (mocked serial) | 10 |
| Graphical authorization (mocked subprocess) | 7 |
| ROS system manager (mocked unit and graph) | 15 |
| JavaScript navigation, cards, refresh, lifecycle and monitoring confirmation | 37 |
| Chromium Configuration, printer picker, wizard and accessibility test groups | 26 |

**261 passing tests/check groups** across the above suites. Browser test groups contain multiple assertions; they are not 26 individual hardware tests. All 47 current HTML/CSS/JS assets were also copied byte-for-byte by a setuptools `build_py` check using the supplied setup.py in a reconstructed package tree. All shared partial templates reside at the top level and match the existing package-data glob; no packaging change was needed. This is not a complete colcon build or clean installation.

The review environment lacked Flask, Werkzeug and the complete current ROS node source tree. Full Flask security/API suites and ROS-node tests must run on Ubuntu. The migrated device-credential and equipment-removal tests, and new real-template/Telegram Flask suite, have been syntax checked only. The older Windows harness is replaced with an isolated Ubuntu Flask equipment-removal regression at its historical filename. No preview server is needed.

## Local automated sign-off

- [ ] Stop monitoring safely; ensure printers are idle. Run the runner in the normal sourced Ubuntu/Jazzy virtual environment: `bash "$M/run_m13_regression.sh"` (see architecture guide for `M`). Require exit status zero.
- [ ] If browser dependencies are installed, run the same runner with `--browser`. Otherwise rely on the recorded simulated browser results and local manual responsive checks; do not describe skipped suites as locally passed.
- [ ] Review and run the existing device credential manager, HTTP receiver authentication and launcher bootstrap tests from the live checkout; their source was not part of the final review bundle. Do not execute legacy tests with production state paths.
- [ ] Confirm the branch contains all accepted patches and no runtime YAML, credentials, admin state, ZIP downloads or generated test artifacts.

## Final physical integration checklist

Use idle printers and a spare ESP32 or equipment whose settings can be safely restored. For actual fault/pause tests use a short supervised test print. Do not unplug an active printer or deliberately create hazardous mechanical conditions. No automatic resume or cancellation is expected anywhere in this workflow.

| ID | Test | Expected outcome | Local sign-off |
| --- | --- | --- | --- |
| F1 | Account login/logout and CSRF | Protected routes reject unauthorized access; correct login opens Dashboard | [ ] |
| F2 | Dashboard with empty, stopped and running backend | Correct saved/applied counts and state; setup prompt only for genuinely empty configuration; diagnostics available | [ ] |
| F3 | Start, stop, apply/restart | Lifecycle state verified; cancelling interruption leaves monitoring unchanged; restart does not start sessions or cancel prints | [ ] |
| F4 | Edit two different devices | Independent detection/notifications; unsaved drafts preserved; correct saved/applied indication | [ ] |
| F5 | Printer registration and editing | Grouped USB aliases, physical cable detection, optional M115 with idle printer/backend stopped; reservations enforced for discovered selection; saved associations preserved | [ ] |
| F6 | Register a new device in Quick Wizard | Duplicate ID rejected; embedded provisioning succeeds; ESP32 reset followed by authenticated heartbeat | [ ] |
| F7 | Quick Wizard Continue and Finish | Verified stop before printer step; failed operations block progression; final fresh heartbeat before Dashboard; monitoring inactive until explicit start | [ ] |
| F8 | Reprovision existing device | Explicit credential replacement; new credential works; previous credential no longer authenticates; no other device affected | [ ] |
| F9 | Two ESP32 devices operating concurrently | Images, telemetry, faults, alarms, printer control remain associated with the correct device | [ ] |
| F10 | Camera updates and disconnection | No loading flicker between normal frames; stale image hidden; no falsely healthy state | [ ] |
| F11 | Supervised fault, acknowledgement, reset and manual resume | Fault pauses affected printer when control is available; acknowledgement does not clear fault; reset does not automatically resume; resume is explicit and safe | [ ] |
| F12 | Printer disconnected while idle, then degraded monitoring | Existing start confirmation and persistent warning; unaffected device remains usable; reconnect does not replay pause or resume | [ ] |
| F13 | Telegram save/test and alarm channels | Global credentials protected; per-device settings effective after application; test message and intended PC/buzzer/Telegram alarm channels function | [ ] |
| F14 | Device and printer removal | Device deletion blocked when backend not verified stopped; removes device and monitor and revokes credential; printer preserved; associated printer deletion blocked until detached | [ ] |
| F15 | Responsive and keyboard use | Shared nav/header, four Configuration sections, six wizard steps; readable narrow layouts and visible focus | [ ] |
| F16 | Desktop relaunch and browser refresh | Latest templates and matching CSS/JS load; no giant logo, missing styles or broken navigation; closing Web UI does not stop independent ROS service | [ ] |

## Deferred backend issue

Temporary printer-status service interruption during Marlin pause confirmation was reported during development. The accepted UI correction distinguishes timeout, restricted paused control and disconnect while keeping warnings. The underlying ROS node/executor behavior has not been corrected or verified with the current node source. Track separately if the user accepts the existing truthful presentation; do not label the backend timeout resolved. Record actual observed printer behavior during F11.

## Definition of done

The requested navigation, shared layout, Dashboard lifecycle/monitoring, four-section Configuration, USB discovery and verification, new-only six-step Quick Wizard and responsive UI have received incremental maintainer acceptance. The final issue may be closed only after the remaining automated and physical checks pass, and the deferred timeout is recorded with its agreed disposition. Do not claim a clean-install test, accessibility certification or safety-rated protection on the basis of these results.
