import os
import sqlite3
import stat
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


MIGRATIONS: tuple[tuple[int, tuple[str, ...]], ...] = (
    (
        1,
        (
            """
            CREATE TABLE entries (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL CHECK (length(trim(user_id)) > 0),
                kind TEXT NOT NULL CHECK (kind IN ('expense', 'income')),
                amount_cents INTEGER NOT NULL
                    CHECK (typeof(amount_cents) = 'integer' AND amount_cents > 0),
                category TEXT NOT NULL CHECK (length(trim(category)) > 0),
                subcategory TEXT NOT NULL CHECK (length(trim(subcategory)) > 0),
                entry_date TEXT NOT NULL CHECK (length(entry_date) = 10),
                note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                deleted_at TEXT,
                version INTEGER NOT NULL DEFAULT 1 CHECK (version > 0)
            )
            """,
            """
            CREATE INDEX idx_entries_user_date_active
            ON entries(user_id, deleted_at, entry_date)
            """,
        ),
    ),
    (
        2,
        (
            """
            CREATE TABLE audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL CHECK (length(trim(user_id)) > 0),
                entry_id TEXT NOT NULL,
                actor TEXT NOT NULL CHECK (actor = 'local_user'),
                tool_name TEXT NOT NULL,
                action TEXT NOT NULL
                    CHECK (action IN ('created', 'updated', 'deleted')),
                occurred_at TEXT NOT NULL,
                before_json TEXT,
                after_json TEXT,
                FOREIGN KEY (entry_id) REFERENCES entries(id)
                    ON DELETE RESTRICT
            )
            """,
            """
            CREATE INDEX idx_audit_user_occurred
            ON audit_log(user_id, occurred_at)
            """,
        ),
    ),
)


@contextmanager
def open_connection(db_path: Path) -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(db_path, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    try:
        yield connection
    finally:
        connection.close()


def initialize_database(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if db_path.is_symlink():
        raise ValueError("The expense database path must not be a symbolic link.")

    try:
        descriptor = os.open(
            db_path,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            stat.S_IRUSR | stat.S_IWUSR,
        )
    except FileExistsError:
        pass
    else:
        os.close(descriptor)

    with open_connection(db_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        try:
            current_version = connection.execute("PRAGMA user_version").fetchone()[0]
            latest_version = MIGRATIONS[-1][0]
            if current_version > latest_version:
                raise RuntimeError(
                    f"Database schema version {current_version} is newer than "
                    f"supported version {latest_version}."
                )

            for version, statements in MIGRATIONS:
                if version <= current_version:
                    continue
                for statement in statements:
                    connection.execute(statement)
                connection.execute(f"PRAGMA user_version = {version}")
            connection.commit()
        except Exception:
            connection.rollback()
            raise

    os.chmod(db_path, stat.S_IRUSR | stat.S_IWUSR)
