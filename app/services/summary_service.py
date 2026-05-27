from __future__ import annotations

import re

from app.config.settings import get_settings
from app.models.enums import SummaryMode
from app.schemas.summary import SummaryResult
from app.services.openai_client import OpenAIClient
from app.services.prompts.summary_prompts import BASE_SYSTEM_PROMPT, get_chunk_prompt, get_reduce_prompt
from app.services.text_utils import chunk_text


class SummaryService:
    def __init__(self, client: OpenAIClient | None = None) -> None:
        self.settings = get_settings()
        self.client = client or OpenAIClient()

    def summarize(self, transcript_text: str, mode: SummaryMode) -> SummaryResult:
        chunks = chunk_text(transcript_text, self.settings.summary_chunk_chars)
        chunk_summaries = [self.client.summarize(BASE_SYSTEM_PROMPT, get_chunk_prompt(mode, chunk)) for chunk in chunks]
        final_text = (
            chunk_summaries[0]
            if len(chunk_summaries) == 1
            else self.client.summarize(BASE_SYSTEM_PROMPT, get_reduce_prompt(mode, chunk_summaries))
        )
        title = self._extract_title(final_text)
        return SummaryResult(title=title, summary_text=final_text)

    @staticmethod
    def _extract_title(summary_text: str) -> str | None:
        match = re.search(r"(?:\*\*)?Тема(?:\*\*)?:\s*(.+)", summary_text)
        return match.group(1).strip() if match else None
