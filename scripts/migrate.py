from __future__ import annotations

import subprocess
import time

from sqlalchemy import create_engine, text

from app.config.settings import get_settings


def wait_for_postgres(max_attempts: int = 30, delay_sec: int = 2) -> None:
    settings = get_settings()
    last_error: Exception | None = None

    for _ in range(max_attempts):
        try:
            engine = create_engine(settings.database_url, pool_pre_ping=True)
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            engine.dispose()
            return
        except Exception as error:  # pragma: no cover
            last_error = error
            time.sleep(delay_sec)

    raise RuntimeError("PostgreSQL is not reachable.") from last_error


def run_migrations() -> None:
    result = subprocess.run(["alembic", "upgrade", "head"], check=False)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    wait_for_postgres()
    run_migrations()
