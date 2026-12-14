# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Network-free regression tests for Telegram polling retries."""
import threading
import unittest
from unittest.mock import Mock, patch

import requests
from fault_detector_nodes.alarms.telegram import TelegramAlarm


class TestTelegramPolling(unittest.TestCase):
    TOKEN = "synthetic-test-secret"

    def make_alarm(self):
        # Exercise the real constructor without starting background workers.
        with patch.object(threading.Thread, "start"):
            alarm = TelegramAlarm(
                acknowledgment_callback=Mock(return_value=True),
                reset_fault_callback=Mock(return_value=True),
                token=self.TOKEN,
                chat_id="12345",
            )
        self.addCleanup(alarm.close)
        return alarm

    @staticmethod
    def response(body=None, status=200):
        response = Mock(spec=requests.Response)
        response.status_code = status
        response.json.return_value = body
        if status >= 400:
            response.raise_for_status.side_effect = requests.HTTPError(
                "request URL contains synthetic-test-secret", response=response
            )
        return response

    def test_failed_attempts_wait_before_retrying(self):
        invalid_json = self.response()
        invalid_json.json.side_effect = ValueError(self.TOKEN)
        failures = {
            "connection": requests.ConnectionError(self.TOKEN),
            "timeout": requests.Timeout(self.TOKEN),
            "unauthorized": self.response(status=401),
            "rate_limit": self.response(status=429),
            "server_error": self.response(status=503),
            "invalid_json": invalid_json,
            "rejected_api": self.response({"ok": False}),
            "missing_update_id": self.response({"ok": True, "result": [{}]}),
            "unexpected": RuntimeError(self.TOKEN),
        }
        for name, failure in failures.items():
            with self.subTest(failure=name):
                alarm = self.make_alarm()
                events = []
                alarm.update_offset = 42

                def get(*args, **kwargs):
                    events.append("get")
                    self.assertEqual(kwargs["params"]["offset"], 42)
                    if events.count("get") == 1:
                        if isinstance(failure, Exception):
                            raise failure
                        return failure
                    alarm.close()
                    return self.response({"ok": True, "result": []})

                def wait(seconds):
                    events.append(("wait", seconds))
                    return False

                with patch.object(alarm._stop_event, "wait", side_effect=wait), \
                        patch("fault_detector_nodes.alarms.telegram.requests.get", side_effect=get), \
                        self.assertLogs(alarm.logger, level="WARNING") as logs:
                    alarm.poll_updates()

                self.assertEqual(events, ["get", ("wait", 5), "get"])
                self.assertNotIn(self.TOKEN, "\n".join(logs.output))
                self.assertEqual(alarm.update_offset, 42)

    def test_successful_polling_has_no_retry_delay(self):
        alarm = self.make_alarm()
        alarm.pending_acknowledgments["button"] = "monitor01"
        updates = [
            {"update_id": 10, "callback_query": {
                "id": "unauthorized", "from": {"id": 999}, "data": "ack:button"}},
            {"update_id": 11, "callback_query": {
                "id": "authorized", "from": {"id": 12345}, "data": "ack:button"}},
        ]
        calls = []

        def get(*args, **kwargs):
            calls.append(dict(kwargs["params"]))
            if len(calls) == 1:
                return self.response({"ok": True, "result": updates})
            alarm.close()
            return self.response({"ok": True, "result": []})

        with patch.object(alarm._stop_event, "wait") as wait, \
                patch.object(alarm, "_answer_callback") as answer, \
                patch("fault_detector_nodes.alarms.telegram.requests.get", side_effect=get):
            alarm.poll_updates()
        wait.assert_not_called()
        alarm.acknowledgment_callback.assert_called_once_with("monitor01")
        answer.assert_called_once_with("authorized", "Alarm acknowledged.")
        self.assertNotIn("offset", calls[0])
        self.assertEqual(calls[1]["offset"], 12)
        self.assertEqual(calls[0]["timeout"], 5)

    def test_close_interrupts_retry_wait(self):
        alarm = self.make_alarm()
        entered_wait = threading.Event()
        real_wait = alarm._stop_event.wait

        def wait(seconds):
            entered_wait.set()
            return real_wait(seconds)

        with patch.object(alarm._stop_event, "wait", side_effect=wait), \
                patch("fault_detector_nodes.alarms.telegram.requests.get",
                      side_effect=requests.ConnectionError("offline")) as get, \
                self.assertLogs(alarm.logger, level="WARNING"):
            worker = threading.Thread(target=alarm.poll_updates, daemon=True)
            worker.start()
            try:
                self.assertTrue(entered_wait.wait(2), "poller never entered retry wait")
                alarm.close()
                worker.join(timeout=1)
                self.assertFalse(worker.is_alive(), "close did not interrupt retry wait")
                get.assert_called_once()
            finally:
                alarm.close()
                worker.join(timeout=6)


if __name__ == "__main__":
    unittest.main()
