from __future__ import annotations

from fastapi import FastAPI

from app.config.settings import get_settings
from app.services.logging import configure_logging

configure_logging()
settings = get_settings()
app = FastAPI(title=settings.app_name)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}
