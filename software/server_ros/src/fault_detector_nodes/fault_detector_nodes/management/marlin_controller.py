from printer_controller import (PrinterController,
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
                 printer_id: str,
                 serial_port: str,
                 baud_rate: int = 250000,
                 timeout: float = 2.0):

        super().__init__(printer_id)
        self.serial_port = serial_port
        self.baud_rate = baud_rate
        self.timeout = timeout
        self.write_timeout = 2.0
        self.reply_timeout = 10.0
        self.pause_confirmation_timeout = 20.0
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
        self._active_prompt = None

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
            self._reader_thread = threading.Thread(target=self._reader_loop, daemon=True)
            self._reader_thread.start()
            self._active_prompt = None
            
            if self.is_marlin():
                self.connection_status = ConnectionStatus.CONNECTED

        except serial.SerialException as error:
            self.disconnect()
            raise PrinterConnectionError(f"Failed to connect to printer {self.printer_id}: {error}") from error
        except PrinterControllerError:
            self.disconnect()
            raise

    def is_marlin(self) -> bool:
        reply = self.get_firmware_info()
        marlin_firmware_detected = any("FIRMWARE_NAME:" in line and "Marlin" in line for line in reply)
        if not marlin_firmware_detected:
            raise PrinterControllerError("Connected device did not identify itself as Marlin")
        return True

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

        if line.startswith("//action:prompt_begin "):
            self._active_prompt = line.removeprefix("//action:prompt_begin ")

        elif line == "//action:prompt_end":
            self._active_prompt = None

        action = self.parse_host_action(line)
        if action:
            self._host_action_queue.put(action)
            if action == "paused":
                self._pause_confirmed.set()
                self._pause_wait_finished.set()
            elif action == "resumed":
                if self._awaiting_m25_ack:
                    self._m25_resume_seen = True
                self._pause_confirmed.clear()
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

        if not self._command_synchronized:
            return PrinterStatus.UNKNOWN

        try:
            reply = self.send_gcode("M27")
        except (PrinterControllerError, PrinterTimeoutError, PrinterConnectionError):
            return PrinterStatus.UNKNOWN

        self._process_host_actions()

        if self._is_paused is True:
            return PrinterStatus.PAUSED

        sd_job = self.parse_m27_response(reply)

        if sd_job is True:
            return PrinterStatus.PRINTING

        if sd_job is False:
            return PrinterStatus.IDLE

        return PrinterStatus.UNKNOWN

    def pause_print(self) -> OperationResult:
        if self.get_connection_status() is not ConnectionStatus.CONNECTED:
            raise PrinterConnectionError("Cannot pause: printer is not connected")
        
        self._process_host_actions()
        if self._is_paused is True:
            return OperationResult(outcome=OperationOutcome.ALREADY_IN_TARGET_STATE)
             
        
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
                self._serial.write(b"M25\n")
                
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

            elif action == "resumed":
                self._is_paused = False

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

        if self._active_prompt == "Nozzle Parked":
            command = b"M876 S0\n"

        elif self._active_prompt == "Paused":
            command = b"M876 S1\n"

        else:
            return OperationResult(
                outcome=OperationOutcome.REJECTED,
                message="No supported resume prompt is active"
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

    def cancel_print(self) -> OperationResult:
        raise NotImplementedError("Marlin cancel_print is not implemented yet")



if __name__ == "__main__":
    printer = MarlinController(
        printer_id="ender3_v2",
        serial_port="/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0",
        baud_rate=250000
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

    try:
        printer.connect()
        print("Connected to Marlin")

        # TEST 1: Idle
        input("\nEnsure the printer is IDLE. Press Enter...")
        check_status("TEST 1: IDLE")

        # TEST 2: Printing
        input(
            "\nStart an SD print from the LCD.\n"
            "Wait until the printhead is actually printing.\n"
            "Press Enter..."
        )
        check_status("TEST 2: PRINTING")

        # TEST 3: Paused
        input(
            "\nPause the print manually using the LCD.\n"
            "Wait until Marlin reports the pause.\n"
            "Press Enter..."
        )
        check_status("TEST 3: PAUSED")

        # TEST 4: Resumed printing
        input(
            "\nResume manually using the LCD.\n"
            "Complete both confirmations if requested.\n"
            "Wait until printing actually resumes.\n"
            "Press Enter..."
        )
        check_status("TEST 4: PRINTING AFTER RESUME")

        # TEST 5: Idle after print
        input(
            "\nFinish or cancel the print using the LCD.\n"
            "Wait until the printer is idle.\n"
            "Press Enter..."
        )
        check_status("TEST 5: IDLE AFTER PRINT")

    finally:
        printer.disconnect()
        print("\nDisconnected from Marlin")
