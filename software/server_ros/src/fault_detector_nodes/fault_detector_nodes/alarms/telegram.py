import requests
import os
import logging

logging.basicConfig(level=logging.INFO)

class TelegramAlarm:
    def __init__(self):
        self.token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")

        self.logger = logging.getLogger(__name__)

        if not self.token or not self.chat_id:
            raise ValueError("Telegram credentials are missing")

        self.url = f"https://api.telegram.org/bot{self.token}/sendMessage"

    def switch_on_alarm(self, device_id, fault_type):
        data = {
            "chat_id": self.chat_id,
            "text": f"🚨 Fault detected!\nPrinter: {device_id}\nFault: {fault_type}"
        }
        response = requests.post(self.url, data=data, timeout=10)

        result = response.json()
        if result.get("ok"):
            self.logger.info("Telegram notification sent successfully")

    def switch_off_alarm(self, device_id, fault_type):
        pass