from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.models.enums import SummaryMode


def summary_mode_keyboard(lecture_record_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    labels = {
        SummaryMode.SHORT: "Кратко",
        SummaryMode.DETAILED: "Подробно",
        SummaryMode.TERMS: "Тезисы + термины",
        SummaryMode.QUIZ: "Тезисы + вопросы",
    }
    for mode, label in labels.items():
        builder.button(text=label, callback_data=f"summary:{lecture_record_id}:{mode.value}")
    builder.adjust(1)
    return builder.as_markup()


def history_open_keyboard(summary_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Открыть", callback_data=f"history_open:{summary_id}")
    return builder.as_markup()
