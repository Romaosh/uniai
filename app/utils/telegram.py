from __future__ import annotations

from collections.abc import Iterable


def split_telegram_message(text: str, limit: int = 3900) -> Iterable[str]:
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    buffer = ""
    for line in text.splitlines(keepends=True):
        if len(buffer) + len(line) > limit and buffer:
            chunks.append(buffer)
            buffer = line
        else:
            buffer += line
    if buffer:
        chunks.append(buffer)
    return chunks
