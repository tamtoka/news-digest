import logging
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from bot.telegram import TelegramError, format_digest
from collectors.rss import collect


LOG = logging.getLogger(__name__)


def send_daily(database, telegram):
    since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="seconds")
    rows = database.latest(since)
    if not rows:
        LOG.info("Утренний дайджест пропущен: за последние сутки новых материалов нет")
        return
    message = format_digest(rows, "Утренний дайджест IT-новостей")
    for chat_id in database.subscribers():
        try:
            telegram.send(chat_id, message)
        except TelegramError as error:
            LOG.warning("%s", error)


def create_scheduler(database, telegram, zone, send_at):
    scheduler = BackgroundScheduler(timezone=zone)
    scheduler.add_job(
        collect, "interval", hours=1, args=(database,), id="collect",
        next_run_time=datetime.now(zone),
    )
    scheduler.add_job(
        send_daily, "cron", hour=send_at.hour, minute=send_at.minute,
        args=(database, telegram), id="morning_digest",
    )
    return scheduler
