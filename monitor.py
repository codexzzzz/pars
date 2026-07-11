"""
Background monitor — polls Fragment/Getgems periodically and pushes
notifications to all subscribed users whose filters match.
"""

import asyncio
import logging
from typing import TYPE_CHECKING

from parser.fragment import fetch_recent_gifts
from bot.messages import format_gift_message

if TYPE_CHECKING:
    from telegram.ext import Application
    from storage.db import Database

logger = logging.getLogger(__name__)

CHECK_INTERVAL = int(__import__("os").environ.get("CHECK_INTERVAL_SEC", "60"))


class GiftMonitor:
    def __init__(self, db: "Database"):
        self.db = db
        self._running = False

    async def start_monitoring(self, application: "Application"):
        self._running = True
        logger.info("Monitor loop started (interval=%ds)", CHECK_INTERVAL)

        # On first run, seed seen-set with current gifts so we don't spam on boot
        try:
            gifts = await fetch_recent_gifts(limit=50)
            for g in gifts:
                self.db.mark_seen(g["id"])
            logger.info("Seeded %d gifts into seen-set on boot", len(gifts))
        except Exception as exc:
            logger.warning("Seed error: %s", exc)

        while self._running:
            await asyncio.sleep(CHECK_INTERVAL)
            await self._check_and_notify(application)
            # Weekly cleanup of old seen records
            try:
                self.db.cleanup_old_seen(keep_days=7)
            except Exception:
                pass

    async def _check_and_notify(self, application: "Application"):
        try:
            gifts = await fetch_recent_gifts(limit=50)
        except Exception as exc:
            logger.warning("Monitor fetch error: %s", exc)
            return

        new_gifts = [g for g in gifts if not self.db.is_seen(g["id"])]
        if not new_gifts:
            return

        for g in new_gifts:
            self.db.mark_seen(g["id"])

        logger.info("Found %d new gift(s), notifying subscribers…", len(new_gifts))

        users = self.db.get_tracking_users()
        for user in users:
            matched = [g for g in new_gifts if self._matches(g, user["filters"])]
            for gift in matched:
                try:
                    text = format_gift_message(gift, new=True)
                    if gift.get("image"):
                        await application.bot.send_photo(
                            chat_id=user["chat_id"],
                            photo=gift["image"],
                            caption=text,
                            parse_mode="HTML",
                        )
                    else:
                        await application.bot.send_message(
                            chat_id=user["chat_id"],
                            text=text,
                            parse_mode="HTML",
                            disable_web_page_preview=False,
                        )
                except Exception as exc:
                    logger.warning(
                        "Failed to notify chat_id=%s: %s", user["chat_id"], exc
                    )

    @staticmethod
    def _matches(gift: dict, filters: dict) -> bool:
        if not filters:
            return True

        color = filters.get("color", "").strip().lower()
        model = filters.get("model", "").strip().lower()

        gift_color = (gift.get("color") or "").lower()
        gift_model = (gift.get("model") or "").lower()

        if color and color not in gift_color and gift_color not in color:
            return False
        if model and model not in gift_model and gift_model not in model:
            return False
        return True
