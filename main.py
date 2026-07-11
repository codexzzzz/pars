import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import asyncio
import logging

from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters

from bot.handlers import (
    start_handler, help_handler, recent_handler,
    track_handler, untrack_handler, filter_handler,
    settings_handler, callback_handler, text_handler
)
from tracker.monitor import GiftMonitor

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)


async def post_init(application: Application) -> None:
    monitor = application.bot_data["monitor"]
    asyncio.create_task(monitor.start_monitoring(application))
    logger.info("Gift monitor started.")


def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise RuntimeError("BOT_TOKEN environment variable is not set!")

    from storage.db import Database
    db = Database()
    db.init()

    monitor = GiftMonitor(db)

    application = (
        Application.builder()
        .token(token)
        .post_init(post_init)
        .build()
    )

    application.bot_data["db"] = db
    application.bot_data["monitor"] = monitor

    application.add_handler(CommandHandler("start", start_handler))
    application.add_handler(CommandHandler("help", help_handler))
    application.add_handler(CommandHandler("recent", recent_handler))
    application.add_handler(CommandHandler("track", track_handler))
    application.add_handler(CommandHandler("untrack", untrack_handler))
    application.add_handler(CommandHandler("filter", filter_handler))
    application.add_handler(CommandHandler("settings", settings_handler))
    application.add_handler(CallbackQueryHandler(callback_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    logger.info("Bot is starting...")
    application.run_polling(allowed_updates=["message", "callback_query"])


if __name__ == "__main__":
    main()
