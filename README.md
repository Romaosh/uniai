# LectoreNoteBot

MVP backend-проект Telegram-бота для обработки аудиозаписей лекций.

- принимает `voice`, `audio` и `document` с аудиофайлом;
- сохраняет файл локально;
- нормализует аудио через `ffmpeg`;
- транскрибирует запись через OpenAI Audio Transcriptions API с моделью `gpt-4o-mini-transcribe`;
- делает суммаризацию через OpenAI `gpt-5-mini`;
- возвращает результат в Telegram;
- хранит историю последних обработок.

## Стек

- Python 3.11+
- aiogram
- FastAPI
- PostgreSQL
- Redis
- Celery
- SQLAlchemy + Alembic
- OpenAI Python SDK
- Docker + Docker Compose
- ffmpeg

## Структура проекта

```text
app/
  clients/
  config/
  database/
  models/
  repositories/
  schemas/
  services/
  utils/
bot/
  handlers/
  keyboards/
  middlewares/
workers/
migrations/
scripts/
storage/
```

## Настройка `.env`

Скопируйте `.env.example` в `.env` и заполните:

```env
BOT_TOKEN=
OPENAI_API_KEY=
DATABASE_URL=postgresql+psycopg://postgres:postgres@postgres:5432/lectorebot
REDIS_URL=redis://redis:6379/0
STORAGE_DIR=./storage
OPENAI_STT_MODEL=gpt-4o-mini-transcribe
OPENAI_STT_LANGUAGE=ru
OPENAI_STT_PROMPT=Это аудиозапись университетской лекции на русском языке. Корректно распознавай научные термины, аббревиатуры, имена собственные и англоязычные вставки. Не добавляй интерпретации и комментарии. Верни точный транскрипт речи.
OPENAI_STT_AUTO_DETECT=false
OPENAI_MODEL=gpt-5-mini
OPENAI_TIMEOUT_SEC=180
SUMMARY_CHUNK_CHARS=12000
MAX_FILE_SIZE_MB=100
MAX_AUDIO_DURATION_MIN=90
MAX_ACTIVE_JOBS_PER_USER=3
LOG_LEVEL=INFO
```

## Запуск одной командой

После заполнения `.env` достаточно:

```bash
docker compose up -d --build
```

Что произойдет:

1. Поднимутся `postgres` и `redis`.
2. Сервис `migrate` дождется PostgreSQL и выполнит `alembic upgrade head`.
3. После успешных миграций стартуют `app`, `bot` и `worker`.

Проверить состояние:

```bash
docker compose ps
docker compose logs -f migrate
docker compose logs -f bot
docker compose logs -f worker
```

Проверить API:

```bash
curl http://localhost:8000/health
```

Остановить:

```bash
docker compose down
```

## Запуск без Docker

1. Поднимите PostgreSQL и Redis.
2. Примените миграции:

```bash
alembic upgrade head
```

3. Запустите FastAPI:

```bash
uvicorn main:app --reload
```

4. Запустите бота:

```bash
python -m bot.main
```

5. Запустите worker:

```bash
celery -A workers.celery_app.celery_app worker --loglevel=info
```

## Поддерживаемые команды бота

- `/start`
- `/help`
- `/history`

## Поддерживаемые режимы summary

- `short` - тема, 5-10 тезисов, короткий вывод
- `detailed` - тема, структурированный конспект, основные блоки, вывод
- `terms` - тема, тезисы, ключевые термины
- `quiz` - тема, тезисы, 5 вопросов для самопроверки

## Ограничения MVP

- максимальный размер файла: `100 MB`
- максимальная длительность: `90 минут`
- максимум `3` активные задачи на пользователя
- поддерживаемые форматы входа: `ogg`, `opus`, `mp3`, `m4a`, `wav`

## Pipeline

1. Бот принимает аудиофайл из Telegram.
2. Файл сохраняется локально.
3. Создается запись в PostgreSQL.
4. Создается Celery job.
5. Worker нормализует аудио через `ffmpeg`.
6. Worker отправляет нормализованный файл в OpenAI Audio API `gpt-4o-mini-transcribe`.
7. Транскрипт и `raw_response` сохраняются в БД.
8. Summary строится через OpenAI `gpt-5-mini`.
9. Результат отправляется пользователю в Telegram.

## Обработка ошибок

- ошибка `ffmpeg` или `ffprobe`
- ошибка запроса к OpenAI Audio API
- превышение лимитов OpenAI Audio API
- таймаут транскрибации
- пустой транскрипт
- невалидный аудиоформат для OpenAI
- слишком большой нормализованный файл для OpenAI Audio API
- ошибка OpenAI summary API
