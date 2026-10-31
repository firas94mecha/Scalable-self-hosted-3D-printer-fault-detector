import requests
import logging
import threading
import secrets
from .config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logging.basicConfig(level=logging.INFO)


class TelegramAlarm:
    def __init__(self, acknowledgment_callback=None , reset_fault_callback=None):
        self.token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID

        self.logger = logging.getLogger(__name__)

        if not self.token or not self.chat_id:
            raise ValueError("Telegram credentials are missing")

        self.url_sendMessage = f"https://api.telegram.org/bot{self.token}/sendMessage"
        self.url_getUpdates = f"https://api.telegram.org/bot{self.token}/getUpdates"
        self.url_answerCallbackQuery = f"https://api.telegram.org/bot{self.token}/answerCallbackQuery"

        self.pending_acknowledgments = {}
        self.pending_resets = {}
        self.pending_faults = []
        self.polling_thread = None
        self.polling_lock = threading.Lock()
        self.update_offset = None

        self.acknowledgment_callback = acknowledgment_callback
        self.reset_fault_callback = reset_fault_callback

    def switch_on_alarm(self, device_id, fault_type):
        token = secrets.token_hex(8)
        data = {
            "chat_id": self.chat_id,
            "text": (
                f"🚨 Fault detected!\n"
                f"Printer: {device_id}\n"
                f"Fault: {fault_type}"
            ),
            "reply_markup": {
                "inline_keyboard": [[
                    {
                        "text": "✅ I noticed",
                        "callback_data": f"ack:{token}"
                    }
                ]]
            }
        }

        try:
            response = requests.post(
                self.url_sendMessage,
                json=data,
                timeout=(3, 5)
            )

            response.raise_for_status()
            result = response.json()

        except (requests.exceptions.RequestException, ValueError) as error:
            self.logger.warning(
                "Telegram notification failed (%s). Local alarms remain active.",
                type(error).__name__
            )
            return False

        if not result.get("ok"):
            self.logger.warning(
                "Telegram API rejected the notification. Local alarms remain active."
            )
            return False

        if result.get("ok"):
            self.logger.info("Telegram notification sent successfully")

            with self.polling_lock:
                self.pending_acknowledgments[token] = device_id
                self.pending_faults.append(fault_type)

                if self.polling_thread is None:
                    self.polling_thread = threading.Thread(target=self.poll_updates, daemon=True)
                    self.polling_thread.start()

    def poll_updates(self):

        while True:
            with self.polling_lock:
                if not self.pending_acknowledgments and not self.pending_resets:
                    self.polling_thread = None
                    self.logger.info("Telegram polling stopped")
                    return

            try:
                params = {
                    "timeout": 5,
                    "allowed_updates": '["callback_query"]'
                }

                if self.update_offset is not None:
                    params["offset"] = self.update_offset

                response = requests.get(self.url_getUpdates, params=params, timeout=(5, 10))
                response.raise_for_status()

                updates = response.json()["result"]

                for update in updates:
                    self.update_offset = update["update_id"] + 1
                    callback = update.get("callback_query")

                    if callback is None:
                        continue

                    # Only the authorized private-chat user may acknowledge
                    if str(callback.get("from", {}).get("id")) != str(self.chat_id):
                        continue

                    data = callback.get("data", "")

                    action, separator, token = data.partition(":")

                    if separator != ":" or action not in ("ack", "reset"):
                        continue

                    if action == "ack":    
                        with self.polling_lock:
                            device_id = self.pending_acknowledgments.get(token)

                        if device_id is not None:
                            try:
                                success = self.acknowledgment_callback(device_id)
                            except Exception:
                                self.logger.exception("Alarm acknowledgment callback failed")
                                success = False

                            if success:

                                self.logger.info(f"Alarm acknowledged: {device_id}")
                    
                    elif action == "reset":
                        with self.polling_lock:
                            reset_request = self.pending_resets.get(token)

                        if reset_request is not None:
                            device_id, faults = reset_request

                            try:
                                success = self.reset_fault_callback()
                            except Exception:
                                self.logger.exception("Fault reset callback failed")
                                success = False

                            if success:
                                with self.polling_lock:
                                    self.pending_resets.pop(token, None)

                                self.logger.info(
                                    f"Faults successfully reset for printer {device_id}")

            except requests.exceptions.HTTPError as e:
                self.logger.warning(
                    "Telegram getUpdates failed: HTTP %s — %s",
                    e.response.status_code,
                    e.response.text[:300]
                )
                threading.Event().wait(5)

    def switch_off_alarm(self, device_id):
        with self.polling_lock:
            tokens = [token for token, pending_device_id in self.pending_acknowledgments.items() if pending_device_id == device_id]

            if not tokens:
                return
            
            reset_token = secrets.token_hex(8)
            self.pending_resets[reset_token] = (device_id, self.pending_faults.copy())

            for token in tokens:
                self.pending_acknowledgments.pop(token)

            faults = self.pending_faults.copy()
            self.pending_faults.clear()
        data = {
            "chat_id": self.chat_id,
            "text": (
                f"✅ Alarms acknowledged!\n"
                f"Printer: {device_id}\n"
                f"Faults: {', '.join(faults)}\n\n"
                f"Have you resolved these issues?"
            ),
            "reply_markup": {
                "inline_keyboard": [[
                    {
                        "text": "✅ Yes, reset faults",
                        "callback_data": f"reset:{reset_token}"
                    }
                ]]
            }
        }

        try:
            response = requests.post(
                self.url_sendMessage,
                json=data,
                timeout=10
            )
            response.raise_for_status()

            if not response.json().get("ok"):
                raise ValueError("Telegram rejected the reset question")

        except (requests.exceptions.RequestException, ValueError) as e:
            self.logger.warning(f"Failed to send reset question: {e}")

            with self.polling_lock:
                self.pending_resets.pop(reset_token, None)
        
    def fault_reset_externally(self, device_id, fault_type):
        with self.polling_lock:
            for token, (pending_device_id, faults) in list(self.pending_resets.items()):

                if pending_device_id != device_id:
                    continue

                if fault_type == "ALL" or fault_type in faults:
                    self.pending_resets.pop(token, None)

if __name__ == "__main__":
    import time

    # Simulate AlarmManager's acknowledgment callback
    def acknowledge_alarm(device_id):
        print(f"Alarm acknowledgment received for printer {device_id}")

        telegram_alarm.switch_off_alarm(device_id)

        return True

    def reset_faults():
        print(f"TEST: Reset requested for printer ")

        return True

    # Initialize TelegramAlarm with the test callback
    telegram_alarm = TelegramAlarm(
        acknowledgment_callback=acknowledge_alarm, 
        reset_fault_callback=reset_faults
    )

    # Simulate two detected faults
    telegram_alarm.switch_on_alarm("1", "runout")
    telegram_alarm.switch_on_alarm("1", "tangle")

    print("Waiting for Telegram acknowledgment...")
    print("Press Ctrl+C to stop the test.")

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nTelegram test stopped.")
