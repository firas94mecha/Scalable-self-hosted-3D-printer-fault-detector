from enum import Enum
from abc import ABC, abstractmethod
from dataclasses import dataclass


class ConnectionStatus(Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    UNKNOWN = "unknown"


class PrinterStatus(Enum):
    PRINTING = "printing"
    PAUSED = "paused"
    FINISHED = "finished"
    IDLE = "idle"
    UNKNOWN = "unknown"


class OperationOutcome(Enum):
    ACCEPTED = "accepted"
    ALREADY_IN_TARGET_STATE = "already_in_target_state"
    UNSUPPORTED = "unsupported"
    REJECTED = "rejected"


@dataclass
class OperationResult:
    outcome: OperationOutcome
    message: str


class PrinterControllerError(Exception):
    pass


class PrinterConnectionError(PrinterControllerError):
    pass


class PrinterTimeoutError(PrinterControllerError):
    pass


class PrinterController(ABC):
    def __init__(self):
        self.connection_status = ConnectionStatus.UNKNOWN
        self.printer_status = PrinterStatus.UNKNOWN

    @abstractmethod
    def get_connection_status(self) -> ConnectionStatus:
        pass

    @abstractmethod
    def get_printer_status(self) -> PrinterStatus:
        pass

    @abstractmethod
    def pause_print(self) -> OperationResult:
        pass

    @abstractmethod
    def resume_print(self) -> OperationResult:
        pass

    @abstractmethod
    def cancel_print(self) -> OperationResult:
        pass


class MockPrinterController(PrinterController):
    def get_connection_status(self) -> ConnectionStatus:
        return self.connection_status

    def get_printer_status(self) -> PrinterStatus:
        return self.printer_status

    def pause_print(self) -> OperationResult:
        connection_status = self.get_connection_status()
        if connection_status != ConnectionStatus.CONNECTED:
            raise PrinterConnectionError(f"Printer is not connected, connection status: {connection_status.value}")

        printr_status = self.get_printer_status()
        if printr_status == PrinterStatus.PAUSED:
            operation_result = OperationResult(
                outcome=OperationOutcome.ALREADY_IN_TARGET_STATE,
                message=f"Printer is already paused!"
            )
            return operation_result
        elif printr_status != PrinterStatus.PRINTING:
            raise PrinterControllerError(f"Printer state {printr_status} is not suitable for pausing!")

        operation_result = OperationResult(
            outcome= OperationOutcome.ACCEPTED,
            message= f"operation result is: {OperationOutcome.ACCEPTED.value}"
        )
        return operation_result

    def resume_print(self) -> OperationResult:
        operation_result = OperationResult(
            outcome=OperationOutcome.UNSUPPORTED,
            message=f"operation result is: {OperationOutcome.UNSUPPORTED.value}"
        )
        return operation_result

    def cancel_print(self) -> OperationResult:
        operation_result = OperationResult(
            outcome=OperationOutcome.UNSUPPORTED,
            message=f"operation result is: {OperationOutcome.UNSUPPORTED.value}"
        )
        return operation_result


if __name__ == "__main__":
    mock = MockPrinterController()
    mock.connection_status = ConnectionStatus.CONNECTED
    mock.printer_status = PrinterStatus.PRINTING
    print(mock.get_connection_status())
    print(mock.get_printer_status())
    print(mock.pause_print())