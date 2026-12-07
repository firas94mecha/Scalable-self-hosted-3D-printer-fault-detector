# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""ROS-import regression test: no real node or printer is instantiated."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from fault_detector_nodes.printer_controller import PrinterControllerNode
from fault_detector_nodes.management import ConnectionStatus

class PrinterFaultGateTests(unittest.TestCase):
    def test_clear_event_does_not_pause(self):
        node=SimpleNamespace(printer_controller=Mock(),get_logger=Mock(),
                             _observe_connection=Mock(return_value=ConnectionStatus.CONNECTED))
        PrinterControllerNode.on_fault_event_receive_callback(node,SimpleNamespace(active=False,fault_type='ALL'))
        node.printer_controller.pause_print.assert_not_called()
        node.printer_controller.resume_print.assert_not_called()
    def test_active_event_still_pauses(self):
        node=SimpleNamespace(printer_controller=Mock(),get_logger=Mock(),
                             _observe_connection=Mock(return_value=ConnectionStatus.CONNECTED))
        node.printer_controller.pause_print.return_value=SimpleNamespace(outcome=SimpleNamespace(value='accepted'),message='paused')
        PrinterControllerNode.on_fault_event_receive_callback(node,SimpleNamespace(active=True,fault_type='runout'))
        node.printer_controller.pause_print.assert_called_once_with()
        node.printer_controller.resume_print.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)
