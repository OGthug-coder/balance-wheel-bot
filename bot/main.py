import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import config
from bot.database.connection import get_db, close_db
from bot.services.scheduler import init_scheduler, restore_all_jobs, scheduler

from bot.handlers import start, checkin, stats, settings, categories


async def main():
    logging.basicConfig(
        level=getattr(logging, config.log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger = logging.getLogger(__name__)

    if not config.bot_token:
        logger.error("BOT_TOKEN is not set! Create .env file from .env.example")
        return

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Register routers
    dp.include_routers(
        start.router,
        checkin.router,
        categories.router,
        settings.router,
        stats.router,
    )

    # Initialize database
    await get_db()
    logger.info("Database initialized")

    # Initialize scheduler
    init_scheduler(bot)
    await restore_all_jobs()
    logger.info("Scheduler started")

    # Set bot commands
    from aiogram.types import BotCommand
    await bot.set_my_commands([
        BotCommand(command="checkin", description="Заполнить колесо баланса"),
        BotCommand(command="today", description="Сегодняшнее колесо"),
        BotCommand(command="stats", description="Графики динамики"),
        BotCommand(command="week", description="Сравнение недель"),
        BotCommand(command="history", description="Колесо за дату"),
        BotCommand(command="addcategory", description="Добавить сферу"),
        BotCommand(command="mycategories", description="Мои сферы"),
        BotCommand(command="settings", description="Настройки"),
        BotCommand(command="help", description="Справка"),
    ])

    logger.info("Bot starting...")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await close_db()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
