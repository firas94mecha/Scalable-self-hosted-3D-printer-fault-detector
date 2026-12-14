# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from .printer_controller import (PrinterController,
                                PrinterBackend,
                                PrinterConfig,
                                PrinterConnectionError,
                                PrinterTimeoutError,
                                PrinterControllerError,
                                PrinterStatus,
                                OperationResult,
                                OperationOutcome,
                                ConnectionStatus,
                                )
from queue import Queue, Empty
import serial
import time
import threading
import re


class MarlinController(PrinterController):
    def __init__(self,
                 monitor_id: str,
                 serial_port: str,
                 baud_rate: int = 250000,
                 timeout: float = 2.0,
                 on_printer_resume_callback=None):

        super().__init__(monitor_id)

        self.on_printer_resume_callback = on_printer_resume_callback

        self.connection_status = ConnectionStatus.DISCONNECTED
        self.serial_port = serial_port
        self.baud_rate = baud_rate
        self.timeout = timeout
        self.write_timeout = 2.0
        self.reply_timeout = 10.0
        self.pause_confirmation_timeout = 90.0
        self.resume_confirmation_timeout = 120.0
        self._serial = None
        self._serial_lock = threading.Lock()
        self._host_action_queue = Queue()
        self._response_queue = Queue()
        self._command_active = threading.Event()
        self._reader_stop = threading.Event()
        self._pause_confirmed = threading.Event()
        self._reader_thread = None
        self._reader_error = None
        self._command_synchronized = True
        self._is_paused: bool | None = None
        self._awaiting_m25_ack = False
        self._m25_resume_seen = False
        self._m25_ack_received = threading.Event()
        self._pause_wait_finished = threading.Event()
        self._pause_request_pending = threading.Event()
        self._active_prompt = None
        self._sd_job_active: bool | None = None
        self._resume_lock = threading.Lock()
        self._prompt_shown = threading.Event()

    def connect(self):
        if self._serial is not None and self._serial.is_open:
            raise PrinterControllerError("Serial port is already open. Disconnect before reconnecting.")

        self.connection_status = ConnectionStatus.CONNECTING
        try:
            self._serial = serial.Serial(
                port=self.serial_port,
                baudrate=self.baud_rate,
                timeout=self.timeout,
                write_timeout=self.write_timeout,
                exclusive=True,
            )
            self._reader_stop.clear()
            self._reader_error = None
            self._command_active.clear()
            self._response_queue = Queue()
            self._host_action_queue = Queue()
            self._is_paused = None
            self._pause_confirmed.clear()
            self._command_synchronized = True
            self._awaiting_m25_ack = False
            self._m25_resume_seen = False
            self._m25_ack_received.clear()
            self._pause_wait_finished.clear()
            self._pause_request_pending.clear()
            self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
            self._reader_thread.start()
            self._active_prompt = None
            self._sd_job_active: bool | None = None
            self._prompt_shown.clear()
            
            if self.is_marlin():
                self.connection_status = ConnectionStatus.CONNECTED

        except serial.SerialException as error:
            self.disconnect()
            raise PrinterConnectionError(f"Failed to connect to printer {self.monitor_id}: {error}") from error
        except PrinterControllerError:
            self.disconnect()
            raise

    def reconnect(self) -> bool:
        """Reconnect only when no old asynchronous resume can use the transport."""
        if not self._resume_lock.acquire(blocking=False):
            return False
        try:
            if self.get_connection_status() is ConnectionStatus.CONNECTED:
                return True
            self.disconnect()
            self.connect()
            return True
        finally:
            self._resume_lock.release()

    def control_ready(self) -> bool:
        return (self.get_connection_status() is ConnectionStatus.CONNECTED
                and self._command_synchronized
                and not self._pause_request_pending.is_set()
                and not self._resume_lock.locked())

    def is_marlin(self) -> bool:

        for attempt in range(1, 4):
            reply = self.get_firmware_info()
            print(f"[MARLIN IDENTIFICATION] Attempt {attempt}/3: {reply!r}",flush=True)
            marlin_firmware_detected = any("FIRMWARE_NAME:" in line and "Marlin" in line for line in reply)
            if marlin_firmware_detected:
                return True
            if attempt < 3:
                time.sleep(1.0)

        raise PrinterControllerError("Connected device did not identify itself as Marlin after 3 attempts")

    def get_firmware_info(self) -> list[str]:
        return self.send_gcode("M115")

    def send_gcode(self, gcode: str) -> list[str]:
        if not gcode.strip() or "\n" in gcode or "\r" in gcode:
            raise ValueError("Expected a single non-empty G-code command")
        with self._serial_lock:
            if self._serial is None or not self._serial.is_open:
                raise PrinterConnectionError("Serial port is not open")
            gcode_bytes = (gcode + "\n").encode("ascii")

            reply = []
            try:
                start = time.monotonic()
                deadline = start + self.reply_timeout

                if not self._command_synchronized:
                    raise PrinterControllerError("Command channel is unsynchronized after a previous failure")

                self._command_active.set()
                self._serial.write(gcode_bytes)

                while True:
                    if self._reader_error is not None:
                        self._command_synchronized = False
                        raise self._reader_error

                    remaining = deadline - time.monotonic()

                    if remaining <= 0:
                        self._command_synchronized = False
                        raise PrinterTimeoutError(f"{gcode} response timeout")
                    try:
                        line = self._response_queue.get(timeout=min(0.2, remaining))
                    except Empty:
                        continue

                    reply.append(line)

                    if line == "ok" or line.startswith("ok "):
                        break
            except serial.SerialTimeoutException as error:
                self._command_synchronized = False
                raise PrinterTimeoutError(f"Serial write timeout while sending {gcode}") from error

            except serial.SerialException as error:
                self._command_synchronized = False
                raise PrinterConnectionError(f"Serial communication failed: {error}") from error

            finally:
                self._command_active.clear()
            return reply

    def disconnect(self):
        with self._serial_lock:
            self._reader_stop.set()
            self._pause_wait_finished.set()

            thread = self._reader_thread

            if thread is threading.current_thread():
                raise PrinterControllerError(
                    "Cannot disconnect from the serial reader thread"
                )

            if thread is not None:
                if thread.is_alive():
                    thread.join(timeout=self.timeout + 1.0)

                if thread.is_alive():
                    raise PrinterControllerError(
                        "Serial reader did not stop within the timeout"
                    )

                self._reader_thread = None

            try:
                if self._serial is not None:
                    self._serial.close()

            finally:
                self._serial = None
                self.connection_status = ConnectionStatus.DISCONNECTED

    def get_connection_status(self) -> ConnectionStatus:
        if self._serial is None or not self._serial.is_open or self._reader_error is not None:
            self.connection_status = ConnectionStatus.DISCONNECTED

        elif self._reader_thread is None:
            if self.connection_status != ConnectionStatus.CONNECTING:
                self.connection_status = ConnectionStatus.DISCONNECTED

        elif not self._reader_thread.is_alive():
            self.connection_status = ConnectionStatus.DISCONNECTED

        return self.connection_status

    def parse_m27_response(self, reply: list[str]) -> bool | None:
        """
        Interpret an M27 response.
        True:  An SD print job is present (printing or paused).
        False: No SD print job is reported.
        None:  The response cannot be interpreted.
        """
        for line in reply:
            if re.fullmatch(r"SD printing byte \d+/\d+", line):
                return True
            elif line in ("Not SD printing", "Not SD printing."):
                return False
        return None

    def parse_host_action(self, line: str) -> str | None:
        prefix = "//action:"
        if not line.startswith(prefix):
            return None

        content = line[len(prefix):].strip()
        if not content:
            return None

        action = content.split(maxsplit=1)[0]
        return action

    def handle_serial_line(self, line: str) -> None:
        """
        Process one line received from Marlin.
        """
        if not line:
            return
        if line == "Done printing file":
            self._host_action_queue.put("sd_job_finished")

        if line.startswith("//action:prompt_begin "):
            self._active_prompt = line.removeprefix("//action:prompt_begin ")
            self._prompt_shown.clear()
            print(f"[PROMPT BEGIN] {self._active_prompt!r}", flush=True)
        elif line == "//action:prompt_show":
            self._prompt_shown.set()
            print(f"[PROMPT SHOW] {self._active_prompt!r}", flush=True)
        elif line == "//action:prompt_end":
            print(f"[PROMPT END] {self._active_prompt!r}", flush=True)
            self._active_prompt = None
            self._prompt_shown.clear()

        action = self.parse_host_action(line)
        if action:
            self._host_action_queue.put(action)
            if action == "paused":
                self._pause_confirmed.set()
                self._pause_wait_finished.set()
                self._pause_request_pending.clear()
            elif action == "resumed":
                if self._awaiting_m25_ack:
                    self._m25_resume_seen = True
                self._pause_confirmed.clear()
                if self.on_printer_resume_callback is not None:
                    self.on_printer_resume_callback()
        elif self._command_active.is_set():
            self._response_queue.put(line)
        elif self._awaiting_m25_ack and self._m25_resume_seen and (line == "ok" or line.startswith("ok ")):
            self._awaiting_m25_ack = False
            self._m25_ack_received.set()
            if self._reader_error is None:
                self._command_synchronized = True

    def _reader_loop(self) -> None:
        try:
            while not self._reader_stop.is_set():
                if self._serial is None or not self._serial.is_open:
                    raise PrinterConnectionError("Serial port is not open")

                line = self._serial.readline().decode("utf-8", errors="replace").strip()
                if line:
                    print(f"[{time.monotonic():.3f}] [SERIAL RX] {line}")
                    self.handle_serial_line(line)
        except (PrinterControllerError, serial.SerialException, OSError) as error:
            if not self._reader_stop.is_set():
                self._reader_error = PrinterConnectionError(f"Serial reader failed: {error}")
                self._pause_wait_finished.set()
        finally:
            self._reader_stop.set()

    def get_printer_status(self) -> PrinterStatus:
        if self.get_connection_status() is not ConnectionStatus.CONNECTED:
            return PrinterStatus.UNKNOWN

        self._process_host_actions()

        if self._is_paused is True:
            return PrinterStatus.PAUSED

        if self._sd_job_active is True:
            return PrinterStatus.PRINTING

        if not self._command_synchronized:
            return PrinterStatus.UNKNOWN

        try:
            reply = self.send_gcode("M27")
        except (PrinterControllerError, PrinterTimeoutError, PrinterConnectionError):
            return PrinterStatus.UNKNOWN

        sd_job = self.parse_m27_response(reply)

        if sd_job is not None:
            self._sd_job_active = sd_job

        self._process_host_actions()

        if self._is_paused is True:
            return PrinterStatus.PAUSED

        if self._sd_job_active is True:
            return PrinterStatus.PRINTING

        if sd_job is False and self._sd_job_active is False:
            return PrinterStatus.IDLE

        return PrinterStatus.UNKNOWN

    def pause_print(self) -> OperationResult:
        if self.get_connection_status() is not ConnectionStatus.CONNECTED:
            raise PrinterConnectionError("Cannot pause: printer is not connected")
        
        self._process_host_actions()
        if self._is_paused is True:
            return OperationResult(outcome=OperationOutcome.ALREADY_IN_TARGET_STATE)
             
        if self._pause_request_pending.is_set():
            return OperationResult(
                outcome=OperationOutcome.REJECTED,
                message=(
                    "An M25 pause request is already pending. "
                    "Pause is not yet confirmed; no duplicate command sent."))

        status = self.get_printer_status()

        if status is not PrinterStatus.PRINTING:
            return OperationResult(
                outcome=OperationOutcome.REJECTED,
                message=f"Pause not sent: printer status is {status.name}")
        
        self._send_pause_request()
        self._pause_wait_finished.wait(timeout=self.pause_confirmation_timeout)
        if self._reader_error is not None:
            raise self._reader_error
        if self._reader_stop.is_set():
            raise PrinterConnectionError("Serial reader stopped while waiting for pause confirmation")
        if self._pause_confirmed.is_set():
            self._process_host_actions()
            return OperationResult(outcome=OperationOutcome.ACCEPTED)

        raise PrinterTimeoutError("M25 transmitted, but Marlin pause confirmation was not received")

    def _send_pause_request(self) -> None:
        with self._serial_lock:
            try:
                if self._reader_error is not None or self._reader_thread is None or not self._reader_thread.is_alive():
                    raise PrinterConnectionError("Serial port is not open")
                if not self._command_synchronized:
                    raise PrinterControllerError("Command channel is not synchronized")
                self._command_synchronized = False
                self._awaiting_m25_ack = True
                self._m25_resume_seen = False
                self._m25_ack_received.clear()
                self._pause_confirmed.clear()
                self._pause_wait_finished.clear()
                self._pause_request_pending.set()
                self._serial.write(b"M25\n")
                print(f"[{time.monotonic():.3f}] [SERIAL TX] M25", flush=True)
                
            except serial.SerialTimeoutException as error:
                self._command_synchronized = False
                raise PrinterTimeoutError(f"Serial write timeout while sending M25") from error

            except serial.SerialException as error:
                self._command_synchronized = False
                raise PrinterConnectionError(f"Serial communication failed: {error}") from error

    def _process_host_actions(self) -> None:
        while True:
            try:
                action = self._host_action_queue.get_nowait()

            except Empty:
                break

            if action == "paused":
                self._is_paused = True
                self._sd_job_active = True

            elif action == "resume":
                self._sd_job_active = True

            elif action == "resumed":
                self._is_paused = False
                self._sd_job_active = True
                # if self.on_printer_resume_callback is not None:
                #     self.on_printer_resume_callback()

            elif action == "cancel":
                self._is_paused = None
                self._sd_job_active = None

            elif action == "sd_job_finished":
                self._is_paused = None
                self._sd_job_active = False

    def _send_resume_confirmation(self) -> OperationResult:
        if self.get_connection_status() is not ConnectionStatus.CONNECTED:
            raise PrinterConnectionError("Cannot resume: printer is not connected")

        self._process_host_actions()

        if self._is_paused is False:
            return OperationResult(
                outcome=OperationOutcome.ALREADY_IN_TARGET_STATE
            )

        if self._is_paused is not True:
            return OperationResult(
                outcome=OperationOutcome.REJECTED,
                message="Printer pause state is unknown"
            )

        if self._active_prompt == "Nozzle Parked":
            command = b"M876 S0\n"

        elif self._active_prompt == "Paused":
            command = b"M876 S1\n"

        else:
            return OperationResult(
                                    outcome=OperationOutcome.REJECTED,
                                    message=(
            f"Unsupported prompt: {self._active_prompt!r}, "
            f"paused={self._is_paused}, "
            f"sd_job={self._sd_job_active}, "
            f"synchronized={self._command_synchronized}"
                )
            )

        with self._serial_lock:
            if self._serial is None or not self._serial.is_open:
                raise PrinterConnectionError("Serial port is not open")

            try:
                written = self._serial.write(command)
                if written != len(command):
                    raise PrinterConnectionError("Incomplete resume command transmission")

            except serial.SerialTimeoutException as error:
                raise PrinterTimeoutError("Resume command write timeout") from error

            except serial.SerialException as error:
                raise PrinterConnectionError("Resume command transmission failed") from error

        return OperationResult(
            outcome=OperationOutcome.ACCEPTED,
            message="Resume confirmation sent to Marlin"
        )

    def resume_print(self) -> OperationResult:
        if self.get_connection_status() is not ConnectionStatus.CONNECTED:
            raise PrinterConnectionError("Cannot resume: printer is not connected")

        self._process_host_actions()

        if self._is_paused is False:
            return OperationResult(
                outcome=OperationOutcome.ALREADY_IN_TARGET_STATE
            )

        if self._is_paused is not True:
            return OperationResult(
                outcome=OperationOutcome.REJECTED,
                message="Printer pause state is unknown"
            )

        if not self._resume_lock.acquire(blocking=False):
            return OperationResult(
                outcome=OperationOutcome.REJECTED,
                message="Resume operation already in progress"
            )

        try:
            threading.Thread(
                target=self._resume_sequence,
                daemon=True,
                name=f"{self.monitor_id}-resume"
            ).start()
        except Exception:
            self._resume_lock.release()
            raise

        return OperationResult(
            outcome=OperationOutcome.ACCEPTED,
            message="Resume sequence started; awaiting Marlin confirmation"
        )

    def _wait_for_resume(self, condition, stage: str) -> None:
        deadline = time.monotonic() + self.resume_confirmation_timeout

        while time.monotonic() < deadline:
            self._process_host_actions()

            if self.get_connection_status() is not ConnectionStatus.CONNECTED:
                raise PrinterConnectionError("Printer disconnected during resume")

            if condition():
                return

            if self._is_paused is not True:
                raise PrinterControllerError(
                    f"Printer left PAUSED state while waiting for {stage}"
                )

            time.sleep(0.1)

        raise PrinterTimeoutError(
            f"Timeout waiting for {stage}; "
            f"paused={self._is_paused!r}, "
            f"prompt={self._active_prompt!r}, "
            f"prompt_shown={self._prompt_shown.is_set()}, "
            f"synchronized={self._command_synchronized}"
        )


    def _resume_sequence(self) -> None:
        try:
            print(
                f"[RESUME START] "
                f"paused={self._is_paused!r}, "
                f"prompt={self._active_prompt!r}, "
                f"prompt_shown={self._prompt_shown.is_set()}, "
                f"synchronized={self._command_synchronized}",
                flush=True
            )
            # Wait until Marlin presents a supported resume prompt.
            self._wait_for_resume(
                lambda: (
                        self._prompt_shown.is_set()
                        and self._active_prompt in ("Nozzle Parked", "Paused")
                ),
                "first resume prompt"
            )

            # First confirmation, if required.
            if self._active_prompt == "Nozzle Parked":
                result = self._send_resume_confirmation()

                if result.outcome is not OperationOutcome.ACCEPTED:
                    raise PrinterControllerError(
                        f"First resume confirmation failed: {result.message}"
                    )

                print("[RESUME] M876 S0 sent", flush=True)

                self._wait_for_resume(
                    lambda: (
                            self._active_prompt == "Paused"
                            and self._prompt_shown.is_set()
                    ),
                    "second resume prompt"
                )

            # Final confirmation.
            result = self._send_resume_confirmation()

            if result.outcome is not OperationOutcome.ACCEPTED:
                raise PrinterControllerError(
                    f"Final resume confirmation failed: {result.message}"
                )

            print("[RESUME] M876 S1 sent", flush=True)

            # Wait for Marlin to confirm completed resumption.
            self._wait_for_resume(
                lambda: self._is_paused is False,
                "//action:resumed"
            )

            print("[RESUME] Printing resumed successfully", flush=True)

        except (PrinterControllerError, PrinterTimeoutError) as error:
            print(f"[RESUME ERROR] {error}", flush=True)

        finally:
            self._resume_lock.release()

    def cancel_print(self) -> OperationResult:
        raise NotImplementedError("Marlin cancel_print is not implemented yet")



if __name__ == "__main__":

    printer = MarlinController(
        monitor_id="ender3_v2",
        serial_port="/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0",
        baud_rate=250000
    )

    # Diagnostic timeout: Marlin may delay processing M25.
    printer.pause_confirmation_timeout = 120.0

    def wait_for(condition, description, timeout=120.0):
        start = time.monotonic()

        print(f"\nWaiting for {description}...")

        while time.monotonic() - start < timeout:

            printer._process_host_actions()

            if printer.get_connection_status() is not ConnectionStatus.CONNECTED:
                raise PrinterConnectionError(
                    f"Printer disconnected while waiting for {description}"
                )

            if condition():
                elapsed = time.monotonic() - start
                print(f"{description} confirmed after {elapsed:.3f} s")
                return

            time.sleep(0.1)

        raise TimeoutError(
            f"Timeout waiting for {description}"
        )


    def check_status(label):
        start = time.monotonic()
        status = printer.get_printer_status()
        elapsed = time.monotonic() - start

        print(f"\n[{label}]")
        print(f"Printer status: {status}")
        print(f"Query duration: {elapsed:.3f} s")
        print(f"Command synchronized: {printer._command_synchronized}")
        print(f"Pause flag: {printer._is_paused}")
        print(f"SD job active: {printer._sd_job_active}")
        print(f"Active prompt: {printer._active_prompt}")

        return status


    try:
        printer.connect()
        print("\nConnected to Marlin")

        # ==========================================
        # TEST 1: IDLE
        # ==========================================

        status = check_status("TEST 1: IDLE")

        if status is not PrinterStatus.IDLE:
            raise RuntimeError("Printer must initially be IDLE")


        # ==========================================
        # TEST 2: PRINTING
        # ==========================================

        input(
            "\nStart an SD print from the LCD.\n"
            "Wait until the printer is actually printing.\n"
            "Press Enter to begin the automatic test..."
        )

        status = check_status("TEST 2: PRINTING")

        if status is not PrinterStatus.PRINTING:
            raise RuntimeError("Printer is not PRINTING")


        # ==========================================
        # TEST 3: AUTOMATIC PAUSE
        # ==========================================

        print("\n========== PAUSE TEST ==========")

        start = time.monotonic()

        result = printer.pause_print()

        elapsed = time.monotonic() - start

        print(f"Pause result: {result}")
        print(f"Pause confirmation time: {elapsed:.3f} s")

        status = check_status("TEST 3: PAUSED")

        if status is not PrinterStatus.PAUSED:
            raise RuntimeError("Printer did not enter PAUSED state")


        # ==========================================
        # TEST 4: AUTOMATIC RESUME
        # ==========================================

        print("\n========== RESUME TEST ==========")

        # First prompt: Nozzle Parked

        wait_for(
            lambda: printer._active_prompt == "Nozzle Parked",
            "Nozzle Parked prompt",
            timeout=180.0
        )

        # Give Marlin time to finish publishing the prompt.
        time.sleep(0.5)

        print("\nSending first resume confirmation: M876 S0")

        result = printer.resume_print()

        print(f"First resume result: {result}")

        if result.outcome is not OperationOutcome.ACCEPTED:
            raise RuntimeError(
                f"First resume confirmation rejected: {result}"
            )


        # Second prompt: Paused

        wait_for(
            lambda: printer._active_prompt == "Paused",
            "Paused prompt",
            timeout=180.0
        )

        time.sleep(0.5)

        print("\nSending second resume confirmation: M876 S1")

        result = printer.resume_print()

        print(f"Second resume result: {result}")

        if result.outcome is not OperationOutcome.ACCEPTED:
            raise RuntimeError(
                f"Second resume confirmation rejected: {result}"
            )


        # Wait for actual resume confirmation

        wait_for(
            lambda: printer._is_paused is False,
            "//action:resumed",
            timeout=180.0
        )


        # ==========================================
        # TEST 5: VERIFY PRINTING
        # ==========================================

        status = check_status("TEST 5: PRINTING AFTER RESUME")

        if status is not PrinterStatus.PRINTING:
            raise RuntimeError(
                "Printer did not return to PRINTING state"
            )

        print("\n======================================")
        print("ALL AUTOMATIC PAUSE/RESUME TESTS PASSED")
        print("======================================")


    except Exception as error:
        print(f"\nTEST FAILED: {type(error).__name__}: {error}")
        raise

    finally:
        printer.disconnect()
        print("\nDisconnected from Marlin")
