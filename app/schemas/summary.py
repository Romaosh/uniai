from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class SummaryResult:
    title: str | None
    summary_text: str
