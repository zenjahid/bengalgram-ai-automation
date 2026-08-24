"""
telegram_notifier.py

Minimal Telegram error notification module.
Sends plain-text messages without emojis.
"""

import os
import requests


class TelegramNotifier:
    def __init__(self, bot_token: str, chat_ids: list[str]):
        self.bot_token = bot_token
        self.chat_ids = chat_ids

    @classmethod
    def from_env(cls):
        token = os.getenv("TELEGRAM_BOT_ACCESS_TOKEN")
        raw = os.getenv("TELEGRAM_NOTIFY_CHAT_IDS", "")
        chat_ids = [c.strip() for c in raw.split(",") if c.strip()]
        if not token or not chat_ids:
            return None
        return cls(token, chat_ids)

    def send(self, message: str) -> None:
        for cid in self.chat_ids:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            try:
                requests.post(url, json={"chat_id": cid, "text": message}, timeout=10)
            except Exception:
                pass


notifier = None


def _ensure_notifier() -> TelegramNotifier | None:
    global notifier
    if notifier is None:
        notifier = TelegramNotifier.from_env()
    return notifier


def notify_error(message: str) -> None:
    n = _ensure_notifier()
    if n:
        n.send(message)


def notify_if_error(**kwargs) -> None:
    """Utility: pass an error string and optionally any context."""
    n = _ensure_notifier()
    if not n:
        return
    parts = [f"[ERROR] {kwargs.pop('error', 'Unknown error')}"]
    for k, v in kwargs.items():
        parts.append(f"{k}: {v}")
    n.send("\n".join(parts))
