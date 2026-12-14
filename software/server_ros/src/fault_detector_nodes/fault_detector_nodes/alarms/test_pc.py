# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Unit tests: python3 test_pc.py (no ROS or desktop required)."""
import subprocess
import threading
import unittest
from unittest.mock import patch

from pc import PCAlarm


class PCAlarmTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.next_id = 100
        self.mock = patch('pc.subprocess.run', side_effect=self.send).start()
        self.addCleanup(patch.stopall)
        self.alarm = PCAlarm()
        self.addCleanup(self.alarm.close)

    def send(self, args, **kwargs):
        self.calls.append(args)
        replace = next((a for a in args if a.startswith('--replace-id=')), None)
        if replace:
            nid = int(replace.split('=')[1])
        else:
            self.next_id += 1
            nid = self.next_id
        return subprocess.CompletedProcess(args, 0, stdout=str(nid)+'\n', stderr='')

    def idle(self):
        with self.alarm._condition:
            self.assertTrue(self.alarm._condition.wait_for(
                lambda: not self.alarm._dirty and not self.alarm._busy, timeout=3))

    def on(self, fault='runout', monitor='m1', device='c1'):
        self.alarm.switch_on_alarm(device, fault, monitor)
        self.idle()

    def off(self, monitor='m1', device='c1'):
        self.alarm.switch_off_alarm(device, monitor)
        self.idle()

    def test_native_critical(self):
        self.on()
        self.assertIn('--urgency=critical', self.calls[0])
        self.assertIn('Filament runout', self.calls[0][-1])
        self.assertIn('Monitor: m1', self.calls[0][-1])
        self.assertIn('Device: c1', self.calls[0][-1])
        self.assertEqual(self.mock.call_args.kwargs['timeout'], 3)

    def test_duplicate_suppressed(self):
        self.on(); self.on()
        self.assertEqual(len(self.calls), 1)

    def test_additional_fault_replaces(self):
        self.on(); self.on('spaghetti')
        self.assertIn('--replace-id=101', self.calls[1])
        self.assertIn('Filament runout, Spaghetti', self.calls[1][-1])

    def test_monitor_isolation(self):
        self.on(); self.on('tangle', 'm2', 'c2'); self.off()
        self.assertNotIn('--replace-id=101', self.calls[1])
        self.assertIn('--replace-id=101', self.calls[2])
        self.assertEqual(self.alarm.pending_faults, {'m2': {'tangle'}})
        self.on('stuck', 'm2', 'c2')
        self.assertIn('--replace-id=102', self.calls[3])

    def test_ack_or_reset_neutral(self):
        self.on(); self.off(); self.off()
        self.assertEqual(len(self.calls), 2)
        self.assertIn('--urgency=normal', self.calls[-1])
        self.assertEqual(self.calls[-1][-2], '3D printer alarm inactive')
        self.assertFalse(self.alarm.pending_faults)

    def test_recurrence_new_id(self):
        self.on(); self.off(); self.on()
        self.assertIn('--urgency=critical', self.calls[-1])
        self.assertFalse(any(a.startswith('--replace-id=') for a in self.calls[-1]))

    def test_inactive_clear(self):
        self.off()
        self.assertEqual(self.calls, [])

    def test_headless_failure_then_other_monitor(self):
        self.mock.side_effect = subprocess.CalledProcessError(1, 'notify-send')
        self.on(); self.off()
        self.assertEqual(self.mock.call_count, 1)
        self.mock.side_effect = self.send
        self.on('tangle', 'm2', 'c2')
        self.assertIn('Filament tangle', self.calls[-1][-1])
        self.assertTrue(self.alarm._worker.is_alive())

    def test_missing_dependency(self):
        self.mock.side_effect = FileNotFoundError()
        self.on()
        self.assertTrue(self.alarm._worker.is_alive())

    def test_timeout(self):
        self.mock.side_effect = subprocess.TimeoutExpired('notify-send', 3)
        self.on()
        self.assertTrue(self.alarm._worker.is_alive())

    def test_invalid_id(self):
        self.mock.side_effect = None
        self.mock.return_value = subprocess.CompletedProcess([], 0, stdout='bad', stderr='')
        self.on(); self.off()
        self.assertEqual(self.mock.call_count, 1)

    def test_nonblocking_and_coalescing(self):
        entered, release = threading.Event(), threading.Event()
        def slow_send(args, **kwargs):
            entered.set()
            if not release.wait(5):
                raise RuntimeError('test did not release sender')
            return self.send(args, **kwargs)
        self.mock.side_effect = slow_send
        self.alarm.switch_on_alarm('c1', 'runout', 'm1')
        self.assertTrue(entered.wait(2))
        try:
            self.alarm.switch_on_alarm('c2', 'stuck', 'm2')
            self.alarm.switch_off_alarm('c2', 'm2')
            self.alarm.switch_off_alarm('c1', 'm1')
            self.assertFalse(self.alarm.pending_faults)
            self.assertEqual(len(self.alarm._dirty), 2)
        finally:
            release.set()
        self.idle()
        self.assertEqual(len(self.calls), 2)
        self.assertIn('--replace-id=101', self.calls[-1])

    def test_markup_escaped(self):
        self.on(device='<b>c1</b>')
        self.assertIn('&lt;b&gt;c1&lt;/b&gt;', self.calls[-1][-1])

    def test_close(self):
        self.alarm.close()
        self.alarm.switch_on_alarm('c1', 'runout', 'm1')
        self.assertFalse(self.alarm._worker.is_alive())
        self.assertEqual(self.mock.call_count, 0)


if __name__ == '__main__':
    unittest.main()
