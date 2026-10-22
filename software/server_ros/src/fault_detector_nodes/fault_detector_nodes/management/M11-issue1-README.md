# M11 — Issue 1: Printer Controller Abstraction

## Objective

Define a firmware-independent Python interface for printer monitoring and control in the **Scalable Self-Hosted 3D Printer Fault Detector**.

The Fault Manager should be able to request printer operations without knowing whether a printer runs Marlin or Klipper. This issue establishes the shared contract and tests it with a mock controller; it does **not** communicate with a physical printer.

## Architecture

```text
Fault Manager (future integration)
          |
          v
ROS 2 Printer Controller node (Issue 2)
          |
          v
PrinterController (abstract interface)
          |
     +----+----+
     |         |
MarlinController  KlipperController
  (Issue 3)       (Issue 4)
     |                |
USB serial / G-code  Moonraker HTTP API
```

`PrinterController` represents **one printer**. Each instance has a `printer_id`. A future management layer can route requests to the appropriate instance when multiple printers are configured.

## Shared interface

The `PrinterController` abstract base class (`ABC`) defines five methods:

| Method | Return type | Contract |
| --- | --- | --- |
| `get_connection_status()` | `ConnectionStatus` | Report the printer's connection state. Real backends must define how communication is verified. |
| `get_printer_status()` | `PrinterStatus` | Retrieve the current available print state. Do not present stale information as a fresh reading. |
| `pause_print()` | `OperationResult` | Request a pause of an active print. |
| `resume_print()` | `OperationResult` | Request resumption of a paused print. |
| `cancel_print()` | `OperationResult` | Request cancellation of the current print. |

Concrete controllers must implement all five methods. The shared abstraction uses only standard Python features; ROS 2, serial I/O, HTTP, and firmware-specific commands belong outside this interface.

### Connection states

| `ConnectionStatus` | Meaning |
| --- | --- |
| `UNKNOWN` | Connectivity has not been established or cannot be determined. |
| `CONNECTING` | Connection verification is in progress. |
| `CONNECTED` | Communication with the printer has been verified. |
| `DISCONNECTED` | Communication is known to be unavailable. |

Detecting a USB device or opening a socket alone is not sufficient proof of a working printer connection.

### Printing states

| `PrinterStatus` | Meaning |
| --- | --- |
| `PRINTING` | A print job is running. |
| `PAUSED` | An active print job is paused. |
| `IDLE` | No active print job is running. |
| `UNKNOWN` | The print state cannot be determined reliably. |

`IDLE` **does not** imply that the build plate is clear or ready for a new print. A separate `FINISHED`/bed-clearance state was considered but removed because managing printed-object removal is outside the fault detector's current scope.

## Operation results and errors

Control methods return an `OperationResult` dataclass containing:

- `outcome: OperationOutcome` — machine-readable result.
- `message: str` — human-readable explanation.

| `OperationOutcome` | Meaning |
| --- | --- |
| `ACCEPTED` | The operation request was accepted; the target physical state is not necessarily confirmed yet. |
| `ALREADY_IN_TARGET_STATE` | The requested state is already observed; no additional command is needed. |
| `UNSUPPORTED` | The backend or current printing mode does not support the operation. |
| `REJECTED` | The operation cannot be performed in the current state or has been refused. |

Expected operational outcomes are represented by `OperationResult`. Communication failures are represented by a shared exception hierarchy:

```text
PrinterControllerError
├── PrinterConnectionError
└── PrinterTimeoutError
```

This keeps calling code independent of backend-specific exceptions such as serial or HTTP library errors. The controller's implementation must translate those errors appropriately.

**Acknowledgment is not confirmation:** a firmware response such as `ok`, or an HTTP response accepting a request, does not by itself prove the printer has physically paused, resumed, or stopped. Real backends must account for command execution and state verification.

## Mock controller

`MockPrinterController` implements the abstract methods without hardware. It stores simulated states and applies these transitions:

| Operation | Initial state | Outcome | Simulated final state |
| --- | --- | --- | --- |
| Pause | `PRINTING` | `ACCEPTED` | `PAUSED` |
| Pause | `PAUSED` | `ALREADY_IN_TARGET_STATE` | `PAUSED` |
| Resume | `PAUSED` | `ACCEPTED` | `PRINTING` |
| Resume | `PRINTING` | `ALREADY_IN_TARGET_STATE` | `PRINTING` |
| Cancel | `PRINTING` or `PAUSED` | `ACCEPTED` | `IDLE` |
| Cancel | `IDLE` | `REJECTED` | `IDLE` |

Operations from other unsuitable or unknown print states are rejected in the current mock. Control operations with an unconnected printer raise `PrinterConnectionError`; `get_printer_status()` also raises that exception when disconnected.

The mock changes states immediately **only to simulate successful operations**. Real controllers must not infer successful physical transitions merely from a command acknowledgment.

## Basic printer configuration

The current design defines a common `PrinterConfig` dataclass with:

- `printer_id: str` — logical identity within the fault-detection system.
- `backend: PrinterBackend` — `MARLIN` or `KLIPPER`.

Printer identity is independent of a USB path or network address. Backend-specific options, such as Marlin's serial port and baud rate or Klipper's Moonraker URL, will be added with the corresponding implementations in Issues 3 and 4.

## Tests

Tests use Python's standard-library `unittest` framework and the mock controller. Verified scenarios include successful pause, resume, and cancellation; rejection of resume after cancellation; reading status while connected; and raising `PrinterConnectionError` when status is requested while disconnected. A disconnected pause-request test was also added as part of the final corrections.

Run the tests from the module containing `unittest.main()`:

```bash
python3 path/to/your_test_file.py
```

Alternatively, use unittest discovery where the test modules follow its naming conventions:

```bash
python3 -m unittest discover -v
```

**Result:** All tests passed in the final local run (reported on completion of Issue 1).

## Scope and limitations

**Completed in Issue 1:**
- Shared abstract controller interface and printer identity.
- Connection and printer-state enums.
- Structured operation outcomes and consistent exception types.
- Common printer configuration fields.
- Hardware-independent mock implementation and unit tests.

**Not implemented in Issue 1:**
- ROS 2 services or node integration (Issue 2).
- Marlin serial connection, G-code exchange, and physical printer tests (Issue 3).
- Klipper/Moonraker API integration (Issue 4).
- Fault Manager control flow, monitoring lifecycle, or multi-printer routing (Issue 5).

Marlin's print-control capabilities also depend on how the job is being executed (for example, printer SD-card printing versus a separate USB G-code host). That behavior must be verified in Issue 3 rather than assumed by the abstraction.

## Conclusion

Issue 1 establishes a small, testable, firmware-independent printer-control contract. Future Marlin and Klipper controllers can implement the same operations while keeping their communication details isolated from the Fault Manager and ROS 2-facing code.
