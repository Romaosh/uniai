from __future__ import annotations

import logging
from pathlib import Path

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, Document, Message
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.models.enums import JobStatus, SummaryMode
from app.repositories.lecture_repository import LectureRepository
from app.repositories.user_repository import UserRepository
from app.schemas.domain import FileUploadPayload
from app.services.file_service import FileService, FileValidationError
from app.utils.telegram import split_telegram_message
from bot.keyboards.summary import summary_mode_keyboard
from workers.tasks import process_lecture_job

router = Router()
logger = logging.getLogger(__name__)


def _extract_audio_payload(message: Message) -> tuple[str, str | None, str | None, int | None, int | None] | None:
    if message.voice:
        return (
            message.voice.file_id,
            "voice.ogg",
            "audio/ogg",
            message.voice.duration,
            message.voice.file_size,
        )
    if message.audio:
        return (
            message.audio.file_id,
            message.audio.file_name,
            message.audio.mime_type,
            message.audio.duration,
            message.audio.file_size,
        )
    if message.document and _is_audio_document(message.document):
        return (
            message.document.file_id,
            message.document.file_name,
            message.document.mime_type,
            None,
            message.document.file_size,
        )
    return None


def _is_audio_document(document: Document) -> bool:
    file_name = (document.file_name or "").lower()
    mime_type = document.mime_type or ""
    return file_name.endswith((".ogg", ".opus", ".mp3", ".m4a", ".wav")) or mime_type.startswith("audio/")


@router.message(F.voice | F.audio | F.document)
async def handle_audio_upload(message: Message, bot: Bot, session: Session) -> None:
    if message.from_user is None:
        return

    payload = _extract_audio_payload(message)
    if payload is None:
        await message.answer("Пришлите voice, audio или document с аудиофайлом.")
        return

    file_id, file_name, mime_type, duration_sec, file_size = payload
    file_service = FileService()
    try:
        file_service.validate(file_name=file_name, mime_type=mime_type, file_size=file_size, duration_sec=duration_sec)
    except FileValidationError as error:
        await message.answer(str(error))
        return

    user_repo = UserRepository(session)
    lecture_repo = LectureRepository(session)
    user = user_repo.get_or_create(
        telegram_user_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    session.flush()

    settings = get_settings()
    if lecture_repo.count_active_jobs_for_user(user.id) >= settings.max_active_jobs_per_user:
        session.rollback()
        await message.answer(f"У вас уже {settings.max_active_jobs_per_user} активные задачи. Дождитесь завершения одной из них.")
        return

    storage_path = file_service.build_storage_path(file_name)
    try:
        telegram_file = await bot.get_file(file_id)
        await bot.download(telegram_file, destination=storage_path)
    except Exception:
        logger.exception("Failed to download Telegram file %s", file_id)
        session.rollback()
        await message.answer("Не удалось скачать файл из Telegram. Попробуйте отправить его еще раз.")
        return

    record = lecture_repo.create_record(
        user_id=user.id,
        payload=FileUploadPayload(
            telegram_file_id=file_id,
            original_file_name=file_name,
            mime_type=mime_type,
            duration_sec=duration_sec,
            file_size=file_size,
            file_path=str(Path(storage_path)),
        ),
    )
    session.commit()

    await message.answer(
        "Файл сохранен. Выберите режим конспекта:",
        reply_markup=summary_mode_keyboard(record.id),
    )


@router.callback_query(F.data.startswith("summary:"))
async def handle_summary_selection(callback: CallbackQuery, session: Session) -> None:
    if callback.from_user is None or callback.message is None:
        return

    _, lecture_record_id_raw, mode_raw = callback.data.split(":")
    lecture_record_id = int(lecture_record_id_raw)
    mode = SummaryMode(mode_raw)

    user = UserRepository(session).get_by_telegram_id(callback.from_user.id)
    if user is None:
        await callback.answer("Пользователь не найден.", show_alert=True)
        return

    lecture_repo = LectureRepository(session)
    record = lecture_repo.get_record(lecture_record_id)
    if record is None or record.user_id != user.id:
        await callback.answer("Запись не найдена.", show_alert=True)
        return
    if lecture_repo.count_active_jobs_for_user(user.id) >= get_settings().max_active_jobs_per_user:
        await callback.answer("Лимит активных задач исчерпан.", show_alert=True)
        return

    job = lecture_repo.create_job(lecture_record_id=lecture_record_id, mode=mode, status=JobStatus.QUEUED)
    session.commit()

    task = process_lecture_job.delay(job.id, callback.from_user.id)
    job.celery_task_id = task.id
    session.commit()

    await callback.message.answer("Запись принята в обработку. Результат придет сюда после завершения.")
    await callback.answer()


@router.callback_query(F.data.startswith("history_open:"))
async def handle_history_open(callback: CallbackQuery, session: Session) -> None:
    if callback.message is None:
        return

    _, summary_id_raw = callback.data.split(":")
    summary = LectureRepository(session).get_summary(int(summary_id_raw))
    if summary is None:
        await callback.answer("Конспект не найден.", show_alert=True)
        return

    for chunk in split_telegram_message(summary.summary_text):
        await callback.message.answer(chunk, parse_mode="Markdown")
    await callback.answer()
