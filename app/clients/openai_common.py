from __future__ import annotations


class OpenAIConfigurationError(RuntimeError):
    pass


def validate_openai_api_key(api_key: str) -> str:
    normalized = api_key.strip()
    if not normalized:
        raise OpenAIConfigurationError("OPENAI_API_KEY is empty. Fill it in .env and restart the containers.")
    return normalized
