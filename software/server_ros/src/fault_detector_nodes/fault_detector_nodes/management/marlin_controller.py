from printer_controller import (PrinterController,
                                PrinterBackend,
                                PrinterConfig,
                                PrinterConnectionError,
                                PrinterTimeoutError,
                                PrinterControllerError,
                                PrinterStatus,
                                OperationResult,
                                ConnectionStatus,
                                )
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
        self._serial = None
        self._serial_lock = threading.Lock()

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
                self._serial.write(gcode_bytes)
                while True:
                    if time.monotonic() >= deadline:
                        raise PrinterTimeoutError(f"{gcode} response timeout")
                    line = self._serial.readline().decode("utf-8", errors="replace").strip()
                    if line:
                        reply.append(line)
                        if line == "ok" or line.startswith("ok "):
                            break

            except serial.SerialTimeoutException as error:
                raise PrinterTimeoutError(f"Serial write timeout while sending {gcode}") from error

            except serial.SerialException as error:
                raise PrinterConnectionError(f"Serial communication failed: {error}") from error

            return reply

    def disconnect(self):

        with self._serial_lock:
            if self._serial is not None:
                try:
                    self._serial.close()
                finally:
                    self._serial = None
                    self.connection_status = ConnectionStatus.DISCONNECTED
            else:
                self.connection_status = ConnectionStatus.DISCONNECTED

    def get_connection_status(self) -> ConnectionStatus:
        if self._serial is None or not self._serial.is_open:
            self.connection_status = ConnectionStatus.DISCONNECTED
            return self.connection_status
        try:
            self.is_marlin()
            self.connection_status = ConnectionStatus.CONNECTED

        except (PrinterControllerError, serial.SerialException):
            self.disconnect()
            return ConnectionStatus.DISCONNECTED

        return ConnectionStatus.CONNECTED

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


    def get_printer_status(self) -> PrinterStatus:
        raise NotImplementedError("Marlin get_printer_status is not implemented yet")

    def pause_print(self) -> OperationResult:
        raise NotImplementedError("Marlin pause_print is not implemented yet")

    def resume_print(self) -> OperationResult:
        raise NotImplementedError("Marlin resume_print is not implemented yet")

    def cancel_print(self) -> OperationResult:
        raise NotImplementedError("Marlin cancel_print is not implemented yet")


if __name__ == "__main__":
    printer = MarlinController(
        printer_id="ender3_v2",
        serial_port="/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0",
        baud_rate=250000
    )
    reply1 = [
        "SD printing byte 1200/10000",
        "ok P15 B15"
    ]

    reply2 = [
        "Not SD printing",
        "ok"
    ]

    reply3 = [
        "Error:Unknown command: M27",
        "ok"
    ]

    reply4 = [
        "ok"
    ]
    replies = [reply1, reply2, reply3, reply4]
    for reply in replies:
        print(printer.parse_m27_response(reply))
    # try:
    #     printer.connect()
    #     print("Initial:", printer.connection_status)
    #
    #     try:
    #         printer.connect()
    #     except PrinterControllerError as error:
    #         print("Second connect rejected:", error)
    #
    #     print("After second attempt:", printer.get_connection_status())
    #
    #     print("\nM27 response:")
    #     reply = printer.send_gcode("M27")
    #     for line in reply:
    #         print(line)
    #
    # except PrinterControllerError as error:
    #     print("Controller error:", error)
    #
    # finally:
    #     printer.disconnect()
    #     print("After disconnect:", printer.connection_status)
