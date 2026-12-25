import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


@dataclass(frozen=True)
class Settings:
    user_id: str
    db_path: Path
    timezone: ZoneInfo


def load_settings(environ: Mapping[str, str] | None = None) -> Settings:
    values = environ if environ is not None else os.environ

    user_id = values.get("EXPENSE_USER_ID", "local_default_user").strip()
    if not user_id:
        raise ValueError("EXPENSE_USER_ID must not be empty.")

    db_path = Path(
        values.get(
            "EXPENSE_DB_PATH",
            "~/.local/share/expense_mcp/ledger.db",
        )
    ).expanduser()
    if not db_path.is_absolute():
        db_path = db_path.resolve()

    timezone_name = values.get("EXPENSE_TIMEZONE", "UTC").strip()
    try:
        timezone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(
            f"Unknown EXPENSE_TIMEZONE value: {timezone_name!r}."
        ) from exc

    return Settings(user_id=user_id, db_path=db_path, timezone=timezone)
