from __future__ import annotations

from openai import OpenAI

from app.clients.openai_common import validate_openai_api_key
from app.config.settings import get_settings


class OpenAIClient:
    def __init__(self) -> None:
        settings = get_settings()
        self.client = OpenAI(
            api_key=validate_openai_api_key(settings.openai_api_key),
            timeout=settings.openai_timeout_sec,
        )
        self.model = settings.openai_model

    def summarize(self, system_prompt: str, user_prompt: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            input=[
                {"role": "system", "content": [{"type": "input_text", "text": system_prompt}]},
                {"role": "user", "content": [{"type": "input_text", "text": user_prompt}]},
            ],
        )
        return response.output_text.strip()
