import requests
import logging
import threading
import secrets
from .config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID

logging.basicConfig(level=logging.INFO)


class TelegramAlarm:
    def __init__(self, acknowledgment_callback=None): # , reset_fault_callback=None):
        self.token = TELEGRAM_BOT_TOKEN
        self.chat_id = TELEGRAM_CHAT_ID

        self.logger = logging.getLogger(__name__)

        if not self.token or not self.chat_id:
            raise ValueError("Telegram credentials are missing")

        self.url_sendMessage = f"https://api.telegram.org/bot{self.token}/sendMessage"
        self.url_getUpdates = f"https://api.telegram.org/bot{self.token}/getUpdates"
        self.url_answerCallbackQuery = f"https://api.telegram.org/bot{self.token}/answerCallbackQuery"

        self.pending_acknowledgments = {}
        self.pending_faults = []
        self.polling_thread = None
        self.polling_lock = threading.Lock()
        self.update_offset = None

        self.acknowledgment_callback = acknowledgment_callback
        # self.reset_fault_callback = reset_fault_callback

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

        self.logger.info("Telegram notification sent successfully")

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
                if not self.pending_acknowledgments:
                    self.polling_thread = None
                    self.logger.info("Telegram polling stopped")
                    return

            try:
                params = {
                    "timeout": 5,
                    "allowed_updates": ["callback_query"]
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

                    if not data.startswith("ack:"):
                        continue

                    token = data[4:]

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

                    try:
                        requests.post(self.url_answerCallbackQuery, 
                                      json={"callback_query_id": callback["id"],
                                            "text": "Acknowledgment request received"},
                                      timeout=5
                                      ).raise_for_status()
                    except requests.exceptions.RequestException:
                        self.logger.warning("Failed to answer Telegram callback")

            except (requests.exceptions.RequestException, ValueError, KeyError) as e:
                self.logger.warning(f"Telegram polling error: {type(e).__name__}")
                threading.Event().wait(2)

    def switch_off_alarm(self, device_id):
        with self.polling_lock:
            tokens = [token for token, pending_device_id in self.pending_acknowledgments.items() if pending_device_id == device_id]

            if not tokens:
                return

            for token in tokens:
                self.pending_acknowledgments.pop(token)

            faults = self.pending_faults.copy()
            self.pending_faults.clear()
        data = {
                "chat_id": self.chat_id,
                "text": (
                    f"🚨 Fault acknowledged!\n"
                    f"Printer: {device_id}\n"
                    f"Fault: {', '.join(faults)}"
                ),
                "reply_markup": {}
                }
        
        response = requests.post(self.url_sendMessage, json=data, timeout=10)

        result = response.json()
        if result.get("ok"):
            self.logger.info("Telegram notification sent successfully")
        self.pending_faults = []



# if __name__ == "__main__":
    # telegram_alarm = TelegramAlarm()
    # telegram_alarm.switch_on_alarm("1", "test_1")
    # # response_reached = True
    # # while response_reached:
    # #     response_reached = telegram_alarm.get_acknowledgment_response()
    # print("Waiting for Telegram acknowledgment...")

    # token, device_id, fault_type = telegram_alarm.callback_queue.get()

    # print(f"Acknowledged: Printer {device_id}, Fault {fault_type}")

    # telegram_alarm.switch_off_alarm(token)

    # if telegram_alarm.polling_thread is not None:
    #     telegram_alarm.polling_thread.join(timeout=12)

    # print("Telegram polling finished")
