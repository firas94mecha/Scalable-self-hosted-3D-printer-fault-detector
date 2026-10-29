# M11 — Marlin Printer Controller

**Project:** Scalable Self-Hosted 3D Printer Fault Detector  
**Milestone:** M11 — Open-Source Printer Control  
**Scope:** Marlin controller implementation for printer-managed SD-card jobs  
**Status:** Core implementation completed and tested on hardware; final integrated acceptance testing is tracked separately in M11 Issue #98  
**Last updated:** 2026-10-29

## Objective

Implement a Marlin backend for the existing `PrinterController` abstraction. The backend must connect to a printer over USB serial, determine its printing state, automatically request a pause when the fault detector reports an active fault, and support **explicitly user-initiated** resumption.

The fault detector does **not** automatically cancel jobs or resume printing when a fault disappears, is acknowledged, or is reset.

## Supported configuration

| Component | Tested configuration |
| --- | --- |
| Printer | Creality Ender 3 V2 |
| Firmware | Marlin 2.1.3, MRiscoC Professional Firmware (`Ender3V2-422-MM`) |
| Host | Ubuntu 24.04 LTS; ROS 2 Jazzy |
| Connection | USB serial at 250000 baud |
| Print source | Printer SD card; job started from the LCD |
| Implementation | Python `MarlinController` using `pyserial` |

**Compatibility boundary:** This implementation controls printer-managed SD jobs. It does not claim support for G-code streamed by OctoPrint or another serial host, nor for Klipper/Moonraker. Those integrations are separate future enhancements.

## Integration overview

```text
ESP32-CAM / filament sensors / vision detector
                    |
                    v
              FaultManager
                    |
             FaultEvent(active=True)
                    |
                    v
          PrinterControllerNode
                    |
                    v
             MarlinController
                    |
                USB serial
                    |
                    v
              Marlin firmware
                    |
               M25: pause

User explicitly requests Resume
                    |
          /printer1/resume_printer
                    |
                    v
             MarlinController
                    |
       Handle supported Marlin prompts
                    |
        M876 S0 -> M876 S1 (if required)
                    |
          //action:resumed confirmation
```

`PrinterControllerNode` owns the ROS 2 integration. `MarlinController` provides printer-specific serial communication and operations. Fault detection and alarm acknowledgment remain separate responsibilities.

## Implemented behavior

### Connection and serial communication

- Opens and closes the configured serial port.
- Uses `M115` to verify that the connected firmware identifies itself as Marlin.
- Uses a dedicated serial-reader thread to receive Marlin messages, including asynchronous `//action:` notifications.
- Serializes writes with a lock and separates ordinary command responses from host-action notifications using queues.
- Waits for `ok` on ordinary synchronous G-code requests; raises errors for timeouts, disconnects, or serial failures.
- Tracks whether the command-response channel is synchronized after an uncertain acknowledgment.

### Printer status

The controller reports `PRINTING`, `PAUSED`, `IDLE`, or `UNKNOWN`.

- `M27` supplies SD-print information when status is not already established.
- Host notifications (`paused`, `resumed`, `resume`, `cancel`) and the observed `Done printing file` message update cached state.
- Cached state avoids unnecessary `M27` queries during known printing/paused states.
- If the state cannot be established reliably, the controller returns `UNKNOWN` rather than guessing.

**Limitation:** Cached status depends on firmware notifications. Normal SD-job completion and other missed-notification cases require verification in the final integration tests.

### Automatic pause

When `PrinterControllerNode` receives an active fault for its printer, it requests `pause_print()`.

1. The controller checks its connection and processed host actions.
2. If the printer is already paused, it returns `ALREADY_IN_TARGET_STATE` instead of sending another command.
3. Otherwise, it writes `M25` over USB serial.
4. It waits for Marlin's `//action:paused` notification.
5. It returns `ACCEPTED` on confirmation, or reports a timeout/error if confirmation is not received.

A received `//action:paused` does **not** necessarily mean that every mechanical parking movement is complete. The physical stopping time must be measured separately.

### User-initiated resume

The current implementation exposes the following ROS 2 service:

```bash
ros2 service call /printer1/resume_printer \
  fault_detector_interfaces/srv/ResumePrinting \
  '{}'
```

The resume workflow was changed from one Marlin confirmation per service request to a **single user-initiated operation** that manages the firmware prompts in a background thread:

1. Check connected/paused state and prevent concurrent resume sequences.
2. Wait for the supported `Nozzle Parked` or `Paused` host prompt.
3. If prompted with `Nozzle Parked`, send `M876 S0`.
4. When prompted with `Paused`, send `M876 S1`.
5. Wait for `//action:resumed` before logging that printing has resumed.

The immediate service response `ACCEPTED` means **the resume worker started**, not that physical printing has already resumed. The worker currently reports later success or failure through its logs.

**Safety policy:** Resume is never triggered automatically by fault clearance, alarm acknowledgment, or reset. The operator must first correct the problem and intentionally request resumption. An explicit guard against resuming with unresolved faults belongs to the final ROS 2 integration acceptance tests.

### Cancellation

`cancel_print()` is not implemented in `MarlinController`. The operator manages cancellation through the printer's existing software/LCD. The detector must not automatically cancel prints.

## Hardware-test findings

| Test or observation | Result |
| --- | --- |
| USB connection and `M115` firmware identification | Verified on Ender 3 V2 |
| State identification: IDLE, PRINTING, PAUSED | Passed in standalone hardware tests |
| Return to PRINTING after LCD/manual Marlin resume | Observed |
| IDLE after LCD cancellation | Observed |
| Automatic pause on first active fault | Observed; `accepted` |
| Second fault while already paused | Observed; `already_in_target_state` |
| Individual prompt confirmations (`M876 S0`, `M876 S1`) | Demonstrated on hardware |
| Background single-request resume orchestration | Implemented; physical resumption observed, but a clean one-request pass and repeatability remain to be verified in Issue #98 |
| Normal SD print completion and stale-state handling | Final acceptance test pending |
| Disconnects, duplicate requests, and resume timeouts | Further integration/mock validation pending |

The standalone `if __name__ == '__main__'` hardware-test section in the latest uploaded module still calls `resume_print()` twice; it must be updated to test the new **one-request** contract before being used as an acceptance test.

## Important finding: workload-dependent pause latency

Repeated physical experiments showed that **USB-triggered `M25` pauses can take approximately 20–60 seconds**, with longer delays during long print movements and shorter delays during shorter movements. This is a practical limitation for fault intervention, even though the pause eventually succeeds.

The current Python pause path sends `M25` directly; it does **not** call `M27` first. Adding `P` to a serial `M25` command is **not** a verified priority mechanism.

### Why the LCD pause appears faster

In the examined MRiscoC/Marlin LCD implementation, the LCD pause path invokes `ui.pause_print()`. With head parking enabled, the firmware uses its internal **injected G-code queue** for a pause sequence resembling `M25 P` followed by `M24`.

Internal injection is different from writing `M25 P` over USB: injected commands can be processed ahead of ordinary queued G-code. This is a plausible explanation for the faster LCD response, but the exact contribution of G-code scheduling versus already-buffered physical movement has not been isolated on the tested printer.

**Do not** send `M25 P` followed by `M24` over USB in an attempt to copy the LCD behavior; serial transmission does not reproduce firmware-level priority injection, and `M24` can resume an SD job. Likewise, `M410` is not a safe substitute for a normal, resumable pause because it may compromise positional accuracy.

A future optional firmware capability could expose a priority pause request while retaining standard `M25` compatibility for unmodified printers. Firmware modification is **out of scope for this issue and v0.1.0**.

### Required limitation in the public release

> Automatic pause is **best effort**, not an immediate emergency stop. Pause latency depends on printer firmware and ongoing motion. This software is not a certified safety system.

## Current limitations

- Supports only SD-card prints managed by the printer, not host-streamed jobs.
- Physical pause latency can be substantial and workload dependent.
- `ACCEPTED` for the asynchronous resume service does not confirm completion; the worker's final result is currently log-based.
- The current controller does not by itself enforce a no-unresolved-faults precondition for resume.
- Some status transitions rely on asynchronous firmware notifications and can require reconciliation.
- Not validated across other Marlin versions, boards, or printer models.
- No automatic cancellation; no Klipper or OctoPrint backend.

## Next step: M11 Issue #98 — Final integration testing

The remaining milestone issue should verify:

- [ ] Normal printing continues without spurious pauses.
- [ ] Each real fault triggers the correct pause path, including a physical stop.
- [ ] Multiple faults do not generate redundant pause requests.
- [ ] Acknowledging and resetting faults never automatically resumes a print.
- [ ] **One** explicit resume-service request completes both Marlin confirmation stages and returns the printer to `PRINTING`.
- [ ] Repeated pause–resume cycles remain functional.
- [ ] Disconnection, timeout, unsupported prompt, and duplicate-request cases fail safely and are visible to the operator.
- [ ] Normal SD-print completion and LCD cancellation produce accurate final status.
- [ ] Fault-to-`M25`, `M25`-to-`//action:paused`, and `M25`-to-physical-stop latency are measured and documented.

## Outcome

The Marlin controller's core implementation is complete for the scoped **Ender 3 V2 / MRiscoC / SD-printing** configuration. Hardware experiments demonstrate serial communication, state tracking, fault-triggered pause requests, and Marlin's interactive resume commands. The observed workload-dependent pause delay is documented as a limitation, not hidden as a pass on response-time performance.

Close this implementation issue after its code and documentation are merged. **M11 itself remains open** until Issue #98 validates the complete end-to-end workflow and outstanding safety/error cases.

## Firmware references

- [Marlin M25 — Pause SD Print](https://marlinfw.org/docs/gcode/M025.html)
- [Marlin M27 — Report SD Print Status](https://marlinfw.org/docs/gcode/M027.html)
- [Marlin M876 — Handle Prompt Response](https://marlinfw.org/docs/gcode/M876.html)
- [MRiscoC Ender3V2S1 firmware repository](https://github.com/mriscoc/Ender3V2S1)
- [Marlin's internal command-queue architecture](https://marlinfw.org/docs/development/code_structure.html)
