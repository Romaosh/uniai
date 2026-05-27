from __future__ import annotations

import asyncio

from aiogram import Bot

from app.config.settings import get_settings
from app.services.logging import configure_logging
from bot.dispatcher import create_dispatcher


async def main() -> None:
    configure_logging()
    settings = get_settings()
    bot = Bot(token=settings.bot_token)
    dispatcher = create_dispatcher()
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
