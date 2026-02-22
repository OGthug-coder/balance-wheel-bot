import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

from bot.keyboards.inline import reminder_keyboard

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()
_bot = None


def init_scheduler(bot):
    global _bot
    _bot = bot
    if not scheduler.running:
        scheduler.start()


async def schedule_user_reminder(telegram_id: int, time_str: str, timezone: str):
    """Schedule or reschedule a daily reminder for a user."""
    job_id = f"reminder_{telegram_id}"

    # Remove existing job
    existing = scheduler.get_job(job_id)
    if existing:
        scheduler.remove_job(job_id)

    hour, minute = map(int, time_str.split(":"))
    tz = pytz.timezone(timezone)

    scheduler.add_job(
        _send_reminder,
        CronTrigger(hour=hour, minute=minute, timezone=tz),
        id=job_id,
        args=[telegram_id],
        replace_existing=True,
    )
    logger.info(f"Scheduled reminder for {telegram_id} at {time_str} ({timezone})")


async def restore_all_jobs():
    """Restore all reminder jobs from DB on bot startup."""
    from bot.database.queries import get_all_active_users
    users = await get_all_active_users()
    for user in users:
        await schedule_user_reminder(
            user["telegram_id"],
            user["reminder_time"],
            user["timezone"],
        )
    logger.info(f"Restored {len(users)} reminder jobs")


async def _send_reminder(telegram_id: int):
    """Send daily reminder to a user."""
    if _bot is None:
        return
    try:
        await _bot.send_message(
            telegram_id,
            "🌙 Привет! Время подвести итоги дня.\n\n"
            "Как прошёл твой день?",
            reply_markup=reminder_keyboard(),
        )
    except Exception as e:
        logger.error(f"Failed to send reminder to {telegram_id}: {e}")
