import logging
import time
from html import escape

import requests


LOG = logging.getLogger(__name__)
EMPTY = "Подборка пока пуста. Попробуй позже."


class TelegramError(Exception):
    def __init__(self, method, status=None):
        self.status = status
        super().__init__(f"Telegram {method}: {status or 'ошибка ответа или соединения'}")


def format_digest(rows, heading):
    if not rows:
        return EMPTY
    lines = [
        f'{index}. <a href="{escape(url, quote=True)}">{escape(title[:220])}</a> · {escape(source)}'
        for index, (title, url, source) in enumerate(rows, start=1)
    ]
    return "\n\n".join([f"<b>{escape(heading)}</b>", *lines])


class Telegram:
    def __init__(self, token):
        self.endpoint = f"https://api.telegram.org/bot{token}/"

    def call(self, method, payload, read_timeout=10):
        try:
            response = requests.post(self.endpoint + method, json=payload, timeout=(5, read_timeout))
            if not response.ok:
                raise TelegramError(method, response.status_code)
            data = response.json()
        except (requests.RequestException, ValueError):
            raise TelegramError(method) from None
        if not isinstance(data, dict) or data.get("ok") is not True:
            raise TelegramError(method)
        return data["result"]

    def send(self, chat_id, message):
        self.call("sendMessage", {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
            "link_preview_options": {"is_disabled": True},
        })

    def poll(self, database):
        offset = 0
        while True:
            try:
                updates = self.call(
                    "getUpdates", {"offset": offset, "timeout": 25, "allowed_updates": ["message"]},
                    read_timeout=35,
                )
            except TelegramError as error:
                if error.status in (401, 404, 409):
                    raise SystemExit(f"{error}. Проверь токен и наличие другого экземпляра бота.") from None
                LOG.warning("%s", error)
                time.sleep(5)
                continue
            for update in updates:
                try:
                    self.handle(update.get("message", {}), database)
                except TelegramError as error:
                    LOG.warning("%s", error)
                offset = update["update_id"] + 1

    def handle(self, message, database):
        if message.get("chat", {}).get("type") != "private":
            return
        chat_id = message["chat"]["id"]
        words = message.get("text", "").split()
        command = words[0].partition("@")[0] if words else ""
        if command == "/start":
            database.subscribe(chat_id)
            self.send(chat_id, "Утренняя подборка включена. /digest — свежие новости, /stop — остановить рассылку.")
        elif command == "/stop":
            database.unsubscribe(chat_id)
            self.send(chat_id, "Рассылка остановлена. Команда /start снова её включит.")
        elif command == "/digest":
            self.send(chat_id, format_digest(database.latest(), "Свежие IT-новости"))
