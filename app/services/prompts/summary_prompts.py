from __future__ import annotations

from app.models.enums import SummaryMode

BASE_SYSTEM_PROMPT = """
Ты помогаешь сделать конспект лекции на русском языке.
Опирайся только на предоставленный транскрипт.
Не выдумывай факты, источники, цифры и термины, которых нет в тексте.
Если данных не хватает, прямо укажи это.
Пиши структурировано, без воды, сохраняя смысл лекции.
Используй Telegram-compatible Markdown.
""".strip()


def get_chunk_prompt(mode: SummaryMode, transcript_chunk: str) -> str:
    instructions = {
        SummaryMode.SHORT: "Сделай краткий конспект: тема, 5-10 тезисов, короткий вывод.",
        SummaryMode.DETAILED: "Сделай подробный конспект: тема, основные блоки, структурированный конспект, вывод.",
        SummaryMode.TERMS: "Сделай конспект: тема, тезисы, ключевые термины с коротким объяснением.",
        SummaryMode.QUIZ: "Сделай конспект: тема, тезисы, 5 вопросов для самопроверки.",
    }[mode]
    return f"{instructions}\n\nТранскрипт:\n{transcript_chunk}"


def get_reduce_prompt(mode: SummaryMode, chunk_summaries: list[str]) -> str:
    instructions = {
        SummaryMode.SHORT: "Собери единый краткий конспект лекции: тема, 5-10 тезисов, короткий вывод.",
        SummaryMode.DETAILED: "Собери единый подробный конспект: тема, основные блоки, структурированный конспект, вывод.",
        SummaryMode.TERMS: "Собери единый конспект: тема, тезисы, ключевые термины с коротким объяснением.",
        SummaryMode.QUIZ: "Собери единый конспект: тема, тезисы, 5 вопросов для самопроверки.",
    }[mode]
    joined = "\n\n".join(f"Часть {index + 1}:\n{summary}" for index, summary in enumerate(chunk_summaries))
    return f"{instructions}\n\nСводки по частям лекции:\n{joined}"
