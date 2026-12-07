# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Shared Telegram notification backend for printer-scoped alarms.

Public callbacks:
    acknowledgment_callback(printer_id) -> bool
    reset_fault_callback(printer_id) -> bool | ROS-style Future

Telegram stores printer IDs only. Device IDs stay in the HTTP/ROS boundary.
"""

import logging
import queue
import secrets
import threading
import time

import requests



class TelegramAlarm:
    POLL_RETRY_SECONDS = 5

    def __init__(self, acknowledgment_callback=None, reset_fault_callback=None, token=None, chat_id=None):
        self.token = token
        self.chat_id = str(chat_id) if chat_id is not None else ""
        if not self.token or not self.chat_id or self.chat_id == "None":
            raise ValueError("Telegram credentials are missing")

        self.logger = logging.getLogger(__name__)
        base_url = f"https://api.telegram.org/bot{self.token}"
        self.url_sendMessage = f"{base_url}/sendMessage"
        self.url_getUpdates = f"{base_url}/getUpdates"
        self.url_answerCallbackQuery = f"{base_url}/answerCallbackQuery"

        self.acknowledgment_callback = acknowledgment_callback
        self.reset_fault_callback = reset_fault_callback

        # Button tokens map to ONE identifier: printer_id.
        self.pending_acknowledgments = {}  # token -> printer_id
        self.pending_resets = {}           # token -> printer_id
        self.pending_faults = {}           # printer_id -> set[fault_type]
        self.resets_in_progress = set()     # tokens with outstanding reset requests
        self.polling_lock = threading.Lock()
        self.update_offset = None

        # Telegram HTTP calls must not block ROS fault callbacks.
        self._send_queue = queue.Queue(maxsize=128)
        self._stop_event = threading.Event()
        self._sender_thread = threading.Thread(
            target=self._send_loop, name="telegram_sender", daemon=True
        )
        self._polling_thread = threading.Thread(
            target=self.poll_updates, name="telegram_poller", daemon=True
        )
        self._sender_thread.start()
        self._polling_thread.start()

    def _enqueue_message(self, payload, kind, token):
        try:
            self._send_queue.put_nowait((payload, kind, token))
            return True
        except queue.Full:
            self.logger.error("Telegram notification queue is full")
            with self.polling_lock:
                if kind == "ack":
                    self.pending_acknowledgments.pop(token, None)
                else:
                    self.pending_resets.pop(token, None)
            return False

    def _send_loop(self):
        while not self._stop_event.is_set():
            try:
                payload, kind, token = self._send_queue.get(timeout=0.5)
            except queue.Empty:
                continue

            try:
                with self.polling_lock:
                    active = token in (
                        self.pending_acknowledgments if kind == "ack"
                        else self.pending_resets
                    )
                if not active:  # Alarm was acknowledged/reset before sending.
                    continue

                response = requests.post(
                    self.url_sendMessage, json=payload, timeout=(3, 5)
                )
                response.raise_for_status()
                if not response.json().get("ok"):
                    raise ValueError("Telegram rejected sendMessage")
            except (requests.exceptions.RequestException, ValueError) as exc:
                self.logger.warning("Telegram notification failed: %s", type(exc).__name__)
                with self.polling_lock:
                    if kind == "ack":
                        self.pending_acknowledgments.pop(token, None)
                    else:
                        self.pending_resets.pop(token, None)
            finally:
                self._send_queue.task_done()

    def _remove_printer_tokens(self, token_map, printer_id):
        """Caller holds polling_lock."""
        for token, owner in list(token_map.items()):
            if owner == printer_id:
                token_map.pop(token, None)

    def switch_on_alarm(self, printer_id, fault_type):
        token = secrets.token_hex(8)
        with self.polling_lock:
            # A new fault makes any earlier reset button unsafe to reuse.
            self._remove_printer_tokens(self.pending_resets, printer_id)
            self.pending_faults.setdefault(printer_id, set()).add(fault_type)
            self.pending_acknowledgments[token] = printer_id

        payload = {
            "chat_id": self.chat_id,
            "text": (
                f"🚨 Fault detected!\n"
                f"Printer: {printer_id}\n"
                f"Fault: {fault_type}"
            ),
            "reply_markup": {
                "inline_keyboard": [[{
                    "text": "✅ I noticed",
                    "callback_data": f"ack:{token}",
                }]]
            },
        }
        return self._enqueue_message(payload, "ack", token)

    def switch_off_alarm(self, printer_id):
        """Called after either ESP or Telegram acknowledges this printer."""
        with self.polling_lock:
            faults = sorted(self.pending_faults.pop(printer_id, set()))
            self._remove_printer_tokens(self.pending_acknowledgments, printer_id)
            if not faults:
                return False  # Repeated acknowledgment: no duplicate reset prompt.

            self._remove_printer_tokens(self.pending_resets, printer_id)
            reset_token = secrets.token_hex(8)
            self.pending_resets[reset_token] = printer_id

        payload = {
            "chat_id": self.chat_id,
            "text": (
                f"✅ Alarms acknowledged!\n"
                f"Printer: {printer_id}\n"
                f"Faults: {', '.join(faults)}\n\n"
                f"Have you resolved these issues?"
            ),
            "reply_markup": {
                "inline_keyboard": [[{
                    "text": "✅ Yes, reset faults",
                    "callback_data": f"reset:{reset_token}",
                }]]
            },
        }
        return self._enqueue_message(payload, "reset", reset_token)

    def fault_reset_externally(self, printer_id, fault_type):
        """Invalidate this printer's old buttons after a fault reset event."""
        with self.polling_lock:
            if fault_type == "ALL":
                self.pending_faults.pop(printer_id, None)
                self._remove_printer_tokens(self.pending_acknowledgments, printer_id)
            else:
                self.pending_faults.get(printer_id, set()).discard(fault_type)
            # Conservative: any external reset invalidates prior reset prompts.
            self._remove_printer_tokens(self.pending_resets, printer_id)

    def _answer_callback(self, callback_id, text):
        try:
            requests.post(
                self.url_answerCallbackQuery,
                json={"callback_query_id": callback_id, "text": text[:200]},
                timeout=(3, 5),
            )
        except requests.exceptions.RequestException as exc:
            self.logger.warning("Cannot answer Telegram button: %s", type(exc).__name__)

    @staticmethod
    def _reset_succeeded(result):
        if isinstance(result, bool):
            return result
        if result is None:
            return False
        # Use the actual success flag from the ROS service response if present.
        for field in ("success", "reset_successful", "faults_reset", "accepted"):
            if hasattr(result, field):
                return bool(getattr(result, field))
        # A completed response without a known status field is not proof of success.
        return False

    def _complete_reset(self, token, printer_id, outcome):
        try:
            result = outcome.result() if hasattr(outcome, "result") else outcome
            success = self._reset_succeeded(result)
        except Exception:
            self.logger.exception("Fault reset service failed for %s", printer_id)
            success = False

        with self.polling_lock:
            self.resets_in_progress.discard(token)
            if success and self.pending_resets.get(token) == printer_id:
                self.pending_resets.pop(token, None)

        if success:
            self.logger.info("Faults reset for printer %s", printer_id)
        else:
            self.logger.warning(
                "Fault reset not confirmed for %s; button remains usable", printer_id
            )

    def _handle_button(self, action, token):
        if action == "ack":
            with self.polling_lock:
                printer_id = self.pending_acknowledgments.get(token)
            if printer_id is None:
                return "This acknowledgment button has expired."
            try:
                success = bool(self.acknowledgment_callback(printer_id))
            except Exception:
                self.logger.exception("Telegram acknowledgment failed for %s", printer_id)
                success = False
            return "Alarm acknowledged." if success else "Acknowledgment failed."

        if action == "reset":
            with self.polling_lock:
                printer_id = self.pending_resets.get(token)
                if printer_id is None:
                    return "This reset button has expired."
                if token in self.resets_in_progress:
                    return "Reset already in progress."
                self.resets_in_progress.add(token)

            try:
                outcome = self.reset_fault_callback(printer_id)
                if hasattr(outcome, "add_done_callback"):
                    outcome.add_done_callback(
                        lambda future: self._complete_reset(token, printer_id, future)
                    )
                    return "Reset requested; awaiting printer service confirmation."
                self._complete_reset(token, printer_id, outcome)
                with self.polling_lock:
                    confirmed = token not in self.pending_resets
                return "Faults reset." if confirmed else "Reset failed or not confirmed."
            except Exception:
                with self.polling_lock:
                    self.resets_in_progress.discard(token)
                self.logger.exception("Cannot request reset for %s", printer_id)
                return "Reset request failed."

        return "Unknown action."

    def poll_updates(self):
        """One polling loop for all printers and one Telegram bot."""
        while not self._stop_event.is_set():
            try:
                params = {
                    "timeout": 5,
                    "allowed_updates": '["callback_query"]',
                }
                if self.update_offset is not None:
                    params["offset"] = self.update_offset
                response = requests.get(
                    self.url_getUpdates, params=params, timeout=(5, 10)
                )
                response.raise_for_status()
                body = response.json()
                if not body.get("ok"):
                    raise ValueError("Telegram rejected getUpdates")

                for update in body.get("result", []):
                    self.update_offset = update["update_id"] + 1
                    callback = update.get("callback_query")
                    if not callback:
                        continue
                    callback_id = callback.get("id")
                    # Current configuration uses one authorized private-chat user.
                    if str(callback.get("from", {}).get("id")) != self.chat_id:
                        continue
                    action, separator, token = callback.get("data", "").partition(":")
                    if not separator:
                        message = "Unknown action."
                    else:
                        message = self._handle_button(action, token)
                    if callback_id:
                        self._answer_callback(callback_id, message)
            except (requests.exceptions.RequestException, ValueError, KeyError) as exc:
                status_code = getattr(exc, "code", None)

                if status_code is None:
                    response = getattr(exc, "response", None)
                    status_code = getattr(response, "status_code", None)

                self.logger.warning(
                    "Telegram polling failed: %s (HTTP %s)",
                    type(exc).__name__,
                    status_code,
                )
                self._stop_event.wait(self.POLL_RETRY_SECONDS)
            except Exception as exc:
                # Exception messages and tracebacks may include the bot URL.
                self.logger.warning(
                    "Unexpected Telegram polling failure: %s", type(exc).__name__
                )
                self._stop_event.wait(self.POLL_RETRY_SECONDS)

    def close(self):
        """Signal both background workers to stop (they are daemon threads)."""
        self._stop_event.set()
