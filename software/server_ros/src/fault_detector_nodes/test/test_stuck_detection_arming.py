# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Focused pure-Python tests, without a running ROS installation."""
import importlib
from pathlib import Path
import sys
import types
import unittest

# Isolate this pure package from ROS-heavy parent package imports.
root = Path(__file__).resolve().parents[1] / 'fault_detector_nodes' / 'filament'
package = types.ModuleType('_arming_test_filament')
package.__path__ = [str(root)]
sys.modules[package.__name__] = package
arming = importlib.import_module(package.__name__ + '.stuck_detection')
FilamentDetector = importlib.import_module(package.__name__ + '.filament_detector').FilamentDetector


class ArmingTests(unittest.TestCase):
    def setUp(self):
        self.now = 0.0
        self.detector = arming.StuckDetectionArming(clock=lambda: self.now)

    def sample(self, frame, count, age=0, boot='boot-a', session=1):
        return self.detector.observe(session, boot, frame, count, age)

    def arm(self):
        self.detector.start_session(1)
        self.assertFalse(self.sample(1, 25, 100000))
        self.assertFalse(self.sample(2, 26, 50))
        self.assertEqual(self.detector.state, arming.ArmingState.ARMED)

    def test_disabled_drops_frames(self):
        self.assertIsNone(self.sample(1, 5, 20000))
        self.assertEqual(self.detector.status()['state'], 'DISABLED')

    def test_start_waits_even_with_old_pulses(self):
        self.detector.start_session(1)
        self.assertFalse(self.sample(1, 25, 60000))
        self.assertFalse(self.sample(2, 25, 90000))
        self.assertEqual(self.detector.state, arming.ArmingState.WAITING_FOR_EXTRUSION)

    def test_zero_counter_baseline(self):
        self.detector.start_session(1)
        self.assertFalse(self.sample(1, 0, 100000))
        self.assertFalse(self.sample(2, 1, 100))
        self.assertEqual(self.detector.state, arming.ArmingState.ARMED)

    def test_armed_stall_boundary(self):
        self.arm()
        self.assertFalse(self.sample(3, 26, 14999))
        self.assertTrue(self.sample(4, 26, 15000))
        self.assertFalse(self.sample(5, 27, 0))
        self.assertEqual(self.detector.state, arming.ArmingState.ARMED)

    def test_arming_sample_is_not_stall(self):
        self.detector.start_session(1)
        self.sample(1, 1, 100000)
        self.assertFalse(self.sample(2, 2, 20000))
        self.assertTrue(self.sample(3, 2, 23000))

    def test_duplicate_start_does_not_disarm(self):
        self.arm()
        self.assertFalse(self.detector.start_session(1))
        self.assertTrue(self.sample(3, 26, 15000))

    def test_new_session_and_old_messages(self):
        self.arm()
        self.assertTrue(self.detector.end_session(1))
        self.assertIsNone(self.sample(3, 26, 15000))
        self.assertFalse(self.detector.start_session(1))
        self.assertTrue(self.detector.start_session(2))
        self.assertFalse(self.detector.end_session(1))
        self.assertIsNone(self.sample(4, 99, session=1))
        self.assertFalse(self.sample(4, 99, 15000, session=2))
        self.assertEqual(self.detector.state, arming.ArmingState.WAITING_FOR_EXTRUSION)

    def test_preparation_warning_without_frames(self):
        self.detector.start_session(1)
        self.now = 599.999
        self.assertFalse(self.detector.status()['preparation_timeout_reached'])
        self.now = 600
        self.assertTrue(self.detector.status()['preparation_timeout_reached'])
        self.assertEqual(self.detector.status()['state'], 'WAITING_FOR_EXTRUSION')
        self.sample(1, 0, 600000)
        self.sample(2, 1, 0)
        self.assertFalse(self.detector.status()['preparation_timeout_reached'])

    def test_missing_counter_is_not_zero(self):
        self.detector.start_session(1)
        self.assertFalse(self.sample(1, None, 100000))
        self.assertFalse(self.detector.status()['telemetry_available'])
        self.assertFalse(self.sample(2, 10, 1000))
        self.assertEqual(self.detector.state, arming.ArmingState.WAITING_FOR_EXTRUSION)

    def test_missing_counter_after_arming(self):
        self.arm()
        self.assertFalse(self.sample(3, None, 30000))
        self.assertEqual(self.detector.status()['state'], 'ARMED')
        self.assertFalse(self.detector.status()['telemetry_available'])
        self.assertTrue(self.sample(4, 26, 33000))

    def test_reboot_while_waiting(self):
        self.detector.start_session(1)
        self.sample(5, 50)
        self.assertFalse(self.sample(1, 99, boot='boot-b'))
        self.assertIsNone(self.sample(6, 51))
        self.assertEqual(self.detector.status()['state'], 'WAITING_FOR_EXTRUSION')
        self.sample(2, 100, boot='boot-b')
        self.assertEqual(self.detector.status()['state'], 'ARMED')

    def test_reboot_while_armed_preserves_state(self):
        self.arm()
        self.assertFalse(self.sample(1, 0, 0, boot='boot-b'))
        self.assertEqual(self.detector.status()['state'], 'ARMED')
        self.assertTrue(self.sample(2, 0, 15000, boot='boot-b'))
        self.assertIsNone(self.sample(99, 99))

    def test_duplicate_and_out_of_order_frames(self):
        self.detector.start_session(1)
        self.sample(10, 4)
        self.assertIsNone(self.sample(10, 5))
        self.assertIsNone(self.sample(9, 6))
        self.assertEqual(self.detector.status()['state'], 'WAITING_FOR_EXTRUSION')
        self.sample(11, 5)
        self.assertEqual(self.detector.status()['state'], 'ARMED')

    def test_regression_does_not_arm(self):
        self.detector.start_session(1)
        self.sample(1, 100)
        self.assertFalse(self.sample(2, 1))
        self.assertEqual(self.detector.status()['reason'], 'invalid_pulse_measurement')
        self.assertFalse(self.sample(3, 100))
        self.assertEqual(self.detector.status()['state'], 'WAITING_FOR_EXTRUSION')

    def test_invalid_measurements(self):
        self.detector.start_session(1)
        for i, count in enumerate((-1, True, 2**64, '1'), 1):
            self.assertFalse(self.sample(i, count, 15000))
            self.assertFalse(self.detector.status()['telemetry_available'])
        self.assertFalse(self.sample(5, 1, -1))
        self.assertFalse(self.detector.status()['telemetry_available'])

    def test_stale_telemetry_is_not_available(self):
        self.arm()
        self.now = 15
        self.assertFalse(self.detector.status()['telemetry_available'])
        self.assertEqual(self.detector.status()['reason'], 'stale_telemetry')
        self.assertTrue(self.sample(3, 26, 15000))
        self.assertTrue(self.detector.status()['telemetry_available'])

    def test_monitor_isolation(self):
        other = arming.StuckDetectionArming(clock=lambda: self.now)
        other.start_session(1)
        self.arm()
        self.assertEqual(other.status()['state'], 'WAITING_FOR_EXTRUSION')
        self.detector.end_session(1)
        self.assertEqual(other.status()['state'], 'WAITING_FOR_EXTRUSION')

    def test_configurable_timeouts(self):
        detector = arming.StuckDetectionArming(3000, 2000, clock=lambda: self.now)
        detector.start_session(1)
        self.now = 2
        self.assertTrue(detector.status()['preparation_timeout_reached'])
        detector.observe(1, 'a', 1, 0, 0)
        detector.observe(1, 'a', 2, 1, 0)
        self.assertTrue(detector.observe(1, 'a', 3, 1, 3000))
        for value in (0, -1, True, 1.2):
            with self.assertRaises(ValueError):
                arming.StuckDetectionArming(value)

    def test_other_faults_still_work_while_waiting_or_legacy(self):
        detector = FilamentDetector()
        detector.stuck_arming.start_session(1)
        self.assertEqual(detector.get_session_filament_flags(1, 'a', 1, 'absent', None, 90000, 'tangle'), (True, False, True))
        self.assertEqual(detector.get_session_filament_flags(1, 'a', 2, 'absent', 0, 90000, 'tangle'), (True, False, True))
        self.assertIsNone(detector.get_session_filament_flags(1, 'a', 2, 'absent', 0, 90000, 'tangle'))

    def test_session_aware_armed_flags_and_disabled_sensor(self):
        detector = FilamentDetector()
        detector.stuck_arming.start_session(1)
        detector.get_session_filament_flags(1, 'a', 1, 'present', 0, 0, 'normal')
        detector.get_session_filament_flags(1, 'a', 2, 'present', 1, 0, 'normal')
        self.assertEqual(detector.get_session_filament_flags(1, 'a', 3, 'present', 1, 15000, 'normal'), (False, True, False))
        detector.detect_motion_flag = False
        self.assertEqual(detector.get_session_filament_flags(1, 'a', 4, 'present', 1, 16000, 'normal'), (False, False, False))

    def test_legacy_entry_point_unchanged(self):
        detector = FilamentDetector()
        self.assertEqual(detector.get_filament_flags('absent', 15000, 'tangle'), (True, True, True))
        self.assertEqual(detector.get_filament_flags('present', 0, 'normal'), (False, False, False))


if __name__ == '__main__':
    unittest.main()
