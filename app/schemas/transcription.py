from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class TranscriptionResult:
    text: str
    language: str | None
    duration_sec: float
    raw_response: dict[str, Any] | str
