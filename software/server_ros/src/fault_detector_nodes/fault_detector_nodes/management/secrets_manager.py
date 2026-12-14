# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

from pathlib import Path
import yaml
import copy
import tempfile
import os
import stat
import re


class SecretsManager:
    def __init__(self, secrets_path: str):
        self.config_path = Path(secrets_path)
        self.secrets = {}

    def load(self):
        with self.config_path.open("r", encoding="utf-8") as file:
            mode = stat.S_IMODE(self.config_path.stat().st_mode)

            if mode & 0o077:
                raise PermissionError(
                    "Secrets file must not be accessible by group or others"
                )
            data = yaml.safe_load(file)
            self.validate(data)

            self.secrets = copy.deepcopy(data)

        return self.get_telegram_credentials()

    def save(self, secrets):
        self.validate(secrets)
        yaml_text = yaml.safe_dump(secrets, sort_keys=False)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", suffix=".tmp", delete=False,
                                             dir=self.config_path.parent) as file:
                temp_path = Path(file.name)
                file.write(yaml_text)
                file.flush()
                os.fsync(file.fileno())
            os.replace(temp_path, self.config_path)
            self.secrets = copy.deepcopy(secrets)
            if os.name == "posix":
                directory_fd = os.open(self.config_path.parent, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)

    def validate(self, secrets):
        if not isinstance(secrets, dict):
            raise ValueError("Invalid secrets configuration")

        telegram = secrets.get("telegram")

        if not isinstance(telegram, dict):
            raise ValueError("Missing Telegram credentials")

        for key in ("bot_token", "chat_id"):
            value = telegram.get(key)

            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Invalid Telegram credential: {key}")

        if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", telegram["bot_token"]):
            raise ValueError("Invalid Telegram bot token format")

        if not re.fullmatch(r"-?[0-9]+", telegram["chat_id"]):
            raise ValueError("Invalid Telegram chat ID format")

    def get_telegram_credentials(self):
        telegram = self.secrets["telegram"]

        return {
            "token": telegram["bot_token"],
            "chat_id": str(telegram["chat_id"])
        }
