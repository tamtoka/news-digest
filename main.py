import argparse
import logging
import os
import re
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

from bot.telegram import Telegram
from collectors.rss import SOURCES, collect
from database.store import Store
from scheduler.jobs import create_scheduler


ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="Сбор и доставка новостного дайджеста")
    parser.add_argument("command", choices=("run", "collect", "preview"), nargs="?", default="run")
    state = Path(os.environ.get("STATE_DIRECTORY") or ROOT / "data")
    parser.add_argument("--db", type=Path, default=state / "news.sqlite3")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_dotenv(ROOT / ".env", encoding="utf-8-sig")

    if args.command == "collect":
        return 0 if collect(Store(args.db)) == len(SOURCES) else 1
    if args.command == "preview":
        for title, url, source in Store(args.db).latest():
            print(f"{title} · {source}\n{url}\n")
        return 0

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token):
        raise SystemExit("Укажи токен новостного Telegram-бота в .env.")
    try:
        send_at = time.fromisoformat(os.environ.get("DIGEST_TIME", "09:00"))
        zone = ZoneInfo(os.environ.get("DIGEST_TIMEZONE", "Asia/Yekaterinburg"))
        if send_at.tzinfo or send_at.second or send_at.microsecond:
            raise ValueError
    except (ValueError, ZoneInfoNotFoundError):
        raise SystemExit("Проверь DIGEST_TIME (часы:минуты) и DIGEST_TIMEZONE.") from None

    database = Store(args.db)
    telegram = Telegram(token)
    scheduler = create_scheduler(database, telegram, zone, send_at)
    scheduler.start()
    logging.info("Бот запущен. Ежедневный дайджест в %s (%s).", send_at.strftime("%H:%M"), zone.key)
    try:
        telegram.poll(database)
    except KeyboardInterrupt:
        logging.info("Бот остановлен.")
    finally:
        scheduler.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
