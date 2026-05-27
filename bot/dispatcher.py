from __future__ import annotations

from aiogram import Dispatcher

from bot.handlers.audio import router as audio_router
from bot.handlers.common import router as common_router
from bot.middlewares.db import DbSessionMiddleware


def create_dispatcher() -> Dispatcher:
    dispatcher = Dispatcher()
    dispatcher.update.middleware(DbSessionMiddleware())
    dispatcher.include_router(common_router)
    dispatcher.include_router(audio_router)
    return dispatcher
