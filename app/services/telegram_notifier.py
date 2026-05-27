from __future__ import annotations

import asyncio
import logging

from aiogram import Bot

from app.config.settings import get_settings
from app.utils.telegram import split_telegram_message

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self) -> None:
        self.settings = get_settings()

    async def _send_async(self, chat_id: int, text: str) -> None:
        bot = Bot(token=self.settings.bot_token)
        try:
            for chunk in split_telegram_message(text):
                await bot.send_message(chat_id=chat_id, text=chunk, parse_mode="Markdown")
        finally:
            await bot.session.close()

    def send_text(self, chat_id: int, text: str) -> None:
        try:
            asyncio.run(self._send_async(chat_id, text))
        except RuntimeError:
            logger.exception("Failed to send notification to Telegram chat_id=%s", chat_id)
