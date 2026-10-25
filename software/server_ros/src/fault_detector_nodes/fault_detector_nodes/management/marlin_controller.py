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

class MarlinController(PrinterController):
    def __init__(self, 
                 printer_id: str,
                 serial_port: str,
                 baudrate: int = 250000,
                 timeout: float = 2.0):
        
        super().__init__(printer_id)
        self.serial_port = serial_port
        self.baudrate = baudrate
        self.timeout = timeout
        self.command_timeout = 10.0
        self._serial = None

    def connect(self):
        self.connection_status = ConnectionStatus.CONNECTING
        try:
            self._serial = serial.Serial(
                port=self.serial_port,
                baudrate=self.baudrate,
                timeout=self.timeout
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

        if self._serial is None or not self._serial.is_open:
            raise PrinterConnectionError("Serial port is not open")

        self._serial.write(b"M115\n")
        start = time.monotonic()
        reply = []
        while True:
            line = self._serial.readline().decode("utf-8", errors="replace").strip()
            # print(line)
            if line:
                reply.append(line)
            elapsed = time.monotonic() - start
            if elapsed >= self.command_timeout:
                raise PrinterTimeoutError("M115 response timeout")
            if line == "ok" or line.startswith("ok ") :
                break
        
        return reply

    
    def disconnect(self):
        self.connection_status = ConnectionStatus.DISCONNECTED
        
        if self._serial is not None:
            self._serial.close()
            self._serial = None

    def get_connection_status(self) -> ConnectionStatus:
        if self._serial is None or not self._serial.is_open:
            self.connection_status = ConnectionStatus.DISCONNECTED
            return self.connection_status
        try:
            self.is_marlin()
            self.connection_status = ConnectionStatus.CONNECTED
                
        except (PrinterControllerError, serial.SerialException):
            self.disconnect()
            raise

        return ConnectionStatus.CONNECTED
        

    def get_printer_status(self) -> PrinterStatus:
        raise NotImplementedError("Marlin get_printer_status is not implemented yet")
    
    def pause_print(self) -> OperationResult:
        raise NotImplementedError("Marlin pause_print is not implemented yet")

    def resume_print(self) -> OperationResult:
        raise NotImplementedError("Marlin resume_print is not implemented yet")

    def cancel_print(self) -> OperationResult:
        raise NotImplementedError("Marlin cancel_print is not implemented yet")


if __name__=="__main__":
    printer = MarlinController(
        printer_id="ender3_v2",
        serial_port="/dev/serial/by-id/usb-1a86_USB_Serial-if00-port0",
        baudrate=250000
    )
    try:
        printer.connect()

        print("After connect:", printer.connection_status)

        status = printer.get_connection_status()
        print("Connection check:", status)

    except PrinterControllerError as error:
        print(f"Controller error: {error}")

    finally:
        printer.disconnect()
        print("After disconnect:", printer.connection_status)