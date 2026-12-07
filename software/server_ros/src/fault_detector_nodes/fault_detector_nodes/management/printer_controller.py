# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from enum import Enum
from abc import ABC, abstractmethod
from dataclasses import dataclass
import unittest


class ConnectionStatus(Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    UNKNOWN = "unknown"


class PrinterStatus(Enum):
    PRINTING = "printing"
    PAUSED = "paused"
    IDLE = "idle"
    UNKNOWN = "unknown"


class OperationOutcome(Enum):
    ACCEPTED = "accepted"
    ALREADY_IN_TARGET_STATE = "already_in_target_state"
    UNSUPPORTED = "unsupported"
    REJECTED = "rejected"


class PrinterBackend(Enum):
    MARLIN = "marlin"
    KLIPPER = "klipper"
    MOCK = "mock"


@dataclass
class OperationResult:
    outcome: OperationOutcome
    message: str = None


@dataclass
class PrinterConfig:
    printer_id: str
    backend: PrinterBackend


class PrinterControllerError(Exception):
    pass


class PrinterConnectionError(PrinterControllerError):
    pass


class PrinterTimeoutError(PrinterControllerError):
    pass


class PrinterController(ABC):
    def __init__(self, monitor_id: str, on_printer_resume_callback=None):
        self.monitor_id = monitor_id
        self.connection_status = ConnectionStatus.CONNECTED
        self.printer_status = PrinterStatus.PRINTING
        self.on_printer_resume_callback = on_printer_resume_callback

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
        connection_status = self.get_connection_status()
        if connection_status != ConnectionStatus.CONNECTED:
            raise PrinterConnectionError(f"Printer is not connected, connection status: {connection_status.value}")
        return self.printer_status

    def pause_print(self) -> OperationResult:
        connection_status = self.get_connection_status()
        if connection_status != ConnectionStatus.CONNECTED:
            raise PrinterConnectionError(f"Printer is not connected, connection status: {connection_status.value}")

        printer_status = self.get_printer_status()
        if printer_status == PrinterStatus.PAUSED:
            operation_result = OperationResult(
                outcome=OperationOutcome.ALREADY_IN_TARGET_STATE,
                message="Printer is already paused!"
            )
            return operation_result
        elif printer_status != PrinterStatus.PRINTING:
            operation_result = OperationResult(
                outcome=OperationOutcome.REJECTED,
                message=f"Printer cannot pause from {printer_status.value} state!"
            )
            return operation_result

        operation_result = OperationResult(
            outcome=OperationOutcome.ACCEPTED,
            message="Printer job is paused"
        )

        self.printer_status = PrinterStatus.PAUSED

        return operation_result

    def resume_print(self) -> OperationResult:
        connection_status = self.get_connection_status()
        if connection_status != ConnectionStatus.CONNECTED:
            raise PrinterConnectionError(f"Printer is not connected, connection status: {connection_status.value}")

        printer_status = self.get_printer_status()
        if printer_status == PrinterStatus.PRINTING:
            operation_result = OperationResult(
                outcome=OperationOutcome.ALREADY_IN_TARGET_STATE,
                message="Printer is already printing!"
            )
            return operation_result
        elif printer_status != PrinterStatus.PAUSED:
            operation_result = OperationResult(
                outcome=OperationOutcome.REJECTED,
                message=f"Printer cannot resume from {printer_status.value} state!"
            )
            return operation_result

        operation_result = OperationResult(
            outcome=OperationOutcome.ACCEPTED,
            message="Printer job is resumed"
        )

        self.printer_status = PrinterStatus.PRINTING

        if self.on_printer_resume_callback is not None:
            self.on_printer_resume_callback()

        return operation_result

    def cancel_print(self) -> OperationResult:
        connection_status = self.get_connection_status()
        if connection_status != ConnectionStatus.CONNECTED:
            raise PrinterConnectionError(f"Printer is not connected, connection status: {connection_status.value}")

        printer_status = self.get_printer_status()
        if printer_status == PrinterStatus.IDLE:
            operation_result = OperationResult(
                outcome=OperationOutcome.ALREADY_IN_TARGET_STATE,
                message="Printer is already IDLE!"
            )
            return operation_result
        elif printer_status == PrinterStatus.UNKNOWN:
            operation_result = OperationResult(
                outcome=OperationOutcome.REJECTED,
                message=f"Printer cannot cancel from {printer_status.value} state!"
            )
            return operation_result

        operation_result = OperationResult(
            outcome=OperationOutcome.ACCEPTED,
            message=f"Printer job is canceled!"
        )

        self.printer_status = PrinterStatus.IDLE

        return operation_result


class TestMockPrinterController(unittest.TestCase):

    def test_pause_when_disconnected(self):
        mock = MockPrinterController("ender3_v2")

        mock.connection_status = ConnectionStatus.CONNECTED
        mock.printer_status = PrinterStatus.PRINTING

        result = mock.pause_print()

        self.assertEqual(result.outcome, OperationOutcome.ACCEPTED)
        self.assertEqual(mock.get_printer_status(), PrinterStatus.PAUSED)

    def test_resume_when_paused(self):
        mock = MockPrinterController("ender3_v2")

        mock.connection_status = ConnectionStatus.CONNECTED
        mock.printer_status = PrinterStatus.PAUSED

        result = mock.resume_print()

        self.assertEqual(result.outcome, OperationOutcome.ACCEPTED)
        self.assertEqual(mock.get_printer_status(), PrinterStatus.PRINTING)

    def test_cancel_when_printing(self):
        mock = MockPrinterController("ender3_v2")

        mock.connection_status = ConnectionStatus.CONNECTED
        mock.printer_status = PrinterStatus.PRINTING

        result = mock.cancel_print()

        self.assertEqual(result.outcome, OperationOutcome.ACCEPTED)
        self.assertEqual(mock.get_printer_status(), PrinterStatus.IDLE)

    def test_resume_after_cancel(self):
        mock = MockPrinterController("ender3_v2")

        mock.connection_status = ConnectionStatus.CONNECTED
        mock.printer_status = PrinterStatus.PRINTING

        mock.cancel_print()
        result = mock.resume_print()

        self.assertEqual(result.outcome, OperationOutcome.REJECTED)
        self.assertEqual(mock.get_printer_status(), PrinterStatus.IDLE)

    def test_get_status_when_disconnected(self):
        mock = MockPrinterController("ender3_v2")

        mock.connection_status = ConnectionStatus.CONNECTED
        mock.printer_status = PrinterStatus.PRINTING

        # Simulate USB disconnection
        mock.connection_status = ConnectionStatus.DISCONNECTED

        with self.assertRaises(PrinterConnectionError):
            mock.get_printer_status()
        # Verify that get_printer_status()
        # raises PrinterConnectionError

    def test_get_status_when_connected(self):
        mock = MockPrinterController("ender3_v2")

        mock.connection_status = ConnectionStatus.CONNECTED
        mock.printer_status = PrinterStatus.PRINTING

        result = mock.get_printer_status()

        self.assertEqual(result, PrinterStatus.PRINTING)

    def test_resume_callback(self):
        from unittest.mock import Mock

        callback = Mock()

        printer = MockPrinterController(monitor_id="printer02", on_printer_resume_callback=callback)

        result = printer.get_printer_status()
        
        printer.pause_print()
        result = printer.get_printer_status()
        self.assertEqual(result, PrinterStatus.PAUSED)
        callback.assert_not_called()
        printer.resume_print()
        callback.assert_called_once()
        self.assertEqual(printer.get_printer_status(), PrinterStatus.PRINTING)




if __name__ == "__main__":
    unittest.main()
    # marlin_printer = PrinterConfig(
    #     printer_id="Printer_1",
    #     backend=PrinterBackend.MARLIN
    # )
    # klipper_printer = PrinterConfig(
    #     printer_id="Printer_2",
    #     backend=PrinterBackend.KLIPPER
    # )
    # print(marlin_printer)
    # print(klipper_printer)
