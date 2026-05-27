from __future__ import annotations

import logging
from pathlib import Path

from celery import Task

from app.clients.openai_transcriptions import (
    OpenAITranscriptionError,
    OpenAITranscriptionFormatError,
    OpenAITranscriptionRateLimitError,
    OpenAITranscriptionSizeError,
    OpenAITranscriptionTimeoutError,
)
from app.clients.openai_common import OpenAIConfigurationError
from app.database.session import SessionLocal
from app.models.enums import JobStatus
from app.repositories.lecture_repository import LectureRepository
from app.services.audio_utils import AudioNormalizationError, normalize_audio
from app.services.lecture_service import LectureService
from app.services.logging import configure_logging
from app.services.summary_service import SummaryService
from app.services.telegram_notifier import TelegramNotifier
from app.services.text_utils import chunk_text
from app.services.transcription_service import EmptyTranscriptionError, TranscriptionService
from workers.celery_app import celery_app

configure_logging()
logger = logging.getLogger(__name__)


class SqlAlchemyTask(Task):
    _session = None

    @property
    def session(self):
        if self._session is None:
            self._session = SessionLocal()
        return self._session

    def after_return(self, *args, **kwargs):
        if self._session is not None:
            self._session.close()
            self._session = None
        super().after_return(*args, **kwargs)


@celery_app.task(bind=True, base=SqlAlchemyTask, name="workers.tasks.process_lecture_job")
def process_lecture_job(self: SqlAlchemyTask, job_id: int, chat_id: int) -> None:
    session = self.session
    lecture_service = LectureService(session)
    lecture_repo = LectureRepository(session)
    notifier = TelegramNotifier()

    job = lecture_repo.get_job(job_id)
    if job is None:
        logger.error("Job not found: %s", job_id)
        return

    record = lecture_repo.get_record(job.lecture_record_id)
    if record is None:
        lecture_service.update_job_status(job_id, JobStatus.FAILED, "Запись не найдена.")
        return

    normalized_path = Path(record.file_path).with_suffix(".normalized.mp3")

    try:
        lecture_service.update_job_status(job_id, JobStatus.PROCESSING_TRANSCRIPTION)
        normalize_audio(record.file_path, normalized_path)

        transcription_service = TranscriptionService()
        transcription = transcription_service.transcribe(str(normalized_path))
        chunks = chunk_text(transcription.text, 12000)
        lecture_service.save_transcript(record.id, transcription, chunk_count=len(chunks))

        lecture_service.update_job_status(job_id, JobStatus.PROCESSING_SUMMARY)
        summary_result = SummaryService().summarize(transcription.text, job.summary_mode)
        lecture_service.save_summary(record.id, job.summary_mode, summary_result)

        lecture_service.update_job_status(job_id, JobStatus.DONE)
        notifier.send_text(chat_id, summary_result.summary_text)
    except (AudioNormalizationError, EmptyTranscriptionError) as error:
        logger.exception("Processing failed for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, f"Обработка не завершилась: {error}")
    except OpenAITranscriptionRateLimitError as error:
        logger.exception("OpenAI rate limit for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, "OpenAI Audio API временно недоступен из-за лимитов. Попробуйте позже.")
    except OpenAITranscriptionTimeoutError as error:
        logger.exception("OpenAI timeout for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, "Транскрибация превысила лимит ожидания OpenAI Audio API.")
    except OpenAITranscriptionFormatError as error:
        logger.exception("OpenAI format error for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, "OpenAI Audio API не смог обработать нормализованный аудиофайл.")
    except OpenAITranscriptionSizeError as error:
        logger.exception("OpenAI size error for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, "Нормализованный аудиофайл слишком большой для OpenAI Audio API.")
    except OpenAITranscriptionError as error:
        logger.exception("OpenAI transcription error for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, "Во время запроса к OpenAI Audio API произошла ошибка.")
    except OpenAIConfigurationError as error:
        logger.exception("OpenAI configuration error for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, "Сервис OpenAI не настроен: заполните OPENAI_API_KEY.")
    except Exception as error:
        logger.exception("Unexpected worker failure for job=%s", job_id)
        lecture_service.update_job_status(job_id, JobStatus.FAILED, str(error))
        notifier.send_text(chat_id, "Во время обработки произошла ошибка ffmpeg, OpenAI Audio API или OpenAI summary API.")
    finally:
        if normalized_path.exists():
            normalized_path.unlink(missing_ok=True)
