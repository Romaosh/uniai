from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.orm import Session

from app.repositories.lecture_repository import LectureRepository
from app.repositories.user_repository import UserRepository
from bot.keyboards.summary import history_open_keyboard

router = Router()

START_TEXT = """
*LectoreNoteBot* принимает лекции в форматах `ogg`, `opus`, `mp3`, `m4a`, `wav`.

Что умеет бот:
- принимает `voice`, `audio` и `document` с аудио;
- транскрибирует запись через OpenAI Audio API `gpt-4o-mini-transcribe`;
- возвращает конспект в одном из 4 режимов.

Режимы:
- `Кратко`
- `Подробно`
- `Тезисы + термины`
- `Тезисы + вопросы`

Как пользоваться:
1. Отправьте аудиофайл.
2. Выберите режим конспекта.
3. Дождитесь результата.
""".strip()

HELP_TEXT = """
Команды:
- `/start` - описание возможностей
- `/help` - команды, форматы и ограничения
- `/history` - последние 10 обработок

Поддерживаемые форматы:
- `ogg` / `opus`
- `mp3`
- `m4a`
- `wav`

Ограничения MVP:
- размер до `100 MB`
- длительность до `90 минут`
- до `3` активных задач на пользователя

Режимы summary:
- `short` - тема, 5-10 тезисов, вывод
- `detailed` - подробный структурированный конспект
- `terms` - тезисы и ключевые термины
- `quiz` - тезисы и 5 вопросов для самопроверки
""".strip()


@router.message(Command("start"))
async def cmd_start(message: Message, session: Session) -> None:
    user_repo = UserRepository(session)
    if message.from_user:
        user_repo.get_or_create(
            telegram_user_id=message.from_user.id,
            username=message.from_user.username,
            first_name=message.from_user.first_name,
        )
        session.commit()
    await message.answer(START_TEXT, parse_mode="Markdown")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, parse_mode="Markdown")


@router.message(Command("history"))
async def cmd_history(message: Message, session: Session) -> None:
    if message.from_user is None:
        return
    user = UserRepository(session).get_by_telegram_id(message.from_user.id)
    if user is None:
        await message.answer("История пока пустая.")
        return

    items = LectureRepository(session).get_history(user.id)
    if not items:
        await message.answer("История пока пустая.")
        return

    for item in items:
        text = (
            f"*Дата:* {item.created_at:%Y-%m-%d %H:%M}\n"
            f"*Файл:* `{item.original_file_name or 'audio'}`\n"
            f"*Режим:* `{item.mode.value}`\n"
            f"*Статус:* `{item.status.value}`"
        )
        markup = history_open_keyboard(item.summary_id) if item.summary_id else None
        await message.answer(text, parse_mode="Markdown", reply_markup=markup)
