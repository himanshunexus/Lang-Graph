import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, tzinfo
from pathlib import Path
from typing import Iterator, Mapping, Protocol, TypedDict
from uuid import uuid4

from .db import initialize_database, open_connection


class EntryPayload(TypedDict):
    kind: str
    amount_cents: int
    category: str
    subcategory: str
    entry_date: str
    note: str


class EntryRecord(EntryPayload):
    id: str
    created_at: str
    updated_at: str
    deleted_at: str | None
    version: int


class CategorySummary(TypedDict):
    kind: str
    category: str
    total_cents: int
    entry_count: int


class LedgerRepository(Protocol):
    def create_entry(
        self,
        user_id: str,
        payload: EntryPayload,
        tool_name: str,
    ) -> EntryRecord: ...

    def get_entry(self, user_id: str, entry_id: str) -> EntryRecord | None: ...

    def list_entries(
        self,
        user_id: str,
        start_date: str,
        end_date: str,
        kind: str | None = None,
    ) -> list[EntryRecord]: ...

    def update_entry(
        self,
        user_id: str,
        entry_id: str,
        expected_version: int,
        changes: Mapping[str, object],
        tool_name: str,
    ) -> EntryRecord | None: ...

    def soft_delete_entry(
        self,
        user_id: str,
        entry_id: str,
        expected_version: int,
        tool_name: str,
    ) -> EntryRecord | None: ...

    def summarize_entries(
        self,
        user_id: str,
        start_date: str,
        end_date: str,
        kind: str | None = None,
    ) -> list[CategorySummary]: ...


@contextmanager
def _write_transaction(connection: sqlite3.Connection) -> Iterator[None]:
    connection.execute("BEGIN IMMEDIATE")
    try:
        yield
    except Exception:
        connection.rollback()
        raise
    else:
        connection.commit()


def _entry_from_row(row: sqlite3.Row) -> EntryRecord:
    return {
        "id": row["id"],
        "kind": row["kind"],
        "amount_cents": row["amount_cents"],
        "category": row["category"],
        "subcategory": row["subcategory"],
        "entry_date": row["entry_date"],
        "note": row["note"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "deleted_at": row["deleted_at"],
        "version": row["version"],
    }


def _snapshot(entry: EntryRecord | None) -> str | None:
    if entry is None:
        return None
    return json.dumps(entry, sort_keys=True, separators=(",", ":"))


class SQLiteLedgerRepository:
    _UPDATE_FIELDS = {
        "kind",
        "amount_cents",
        "category",
        "subcategory",
        "entry_date",
        "note",
    }

    def __init__(self, db_path: Path, timezone: tzinfo) -> None:
        self.db_path = db_path
        self.timezone = timezone
        initialize_database(self.db_path)

    def _now(self) -> str:
        return datetime.now(self.timezone).isoformat(timespec="seconds")

    @staticmethod
    def _insert_audit(
        connection: sqlite3.Connection,
        *,
        user_id: str,
        entry_id: str,
        tool_name: str,
        action: str,
        occurred_at: str,
        before: EntryRecord | None,
        after: EntryRecord,
    ) -> None:
        connection.execute(
            """
            INSERT INTO audit_log (
                user_id, entry_id, actor, tool_name, action, occurred_at,
                before_json, after_json
            ) VALUES (?, ?, 'local_user', ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                entry_id,
                tool_name,
                action,
                occurred_at,
                _snapshot(before),
                _snapshot(after),
            ),
        )

    def create_entry(
        self,
        user_id: str,
        payload: EntryPayload,
        tool_name: str = "add_entry",
    ) -> EntryRecord:
        now = self._now()
        entry_id = str(uuid4())
        entry: EntryRecord = {
            "id": entry_id,
            **payload,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None,
            "version": 1,
        }
        with open_connection(self.db_path) as connection:
            with _write_transaction(connection):
                connection.execute(
                    """
                    INSERT INTO entries (
                        id, user_id, kind, amount_cents, category, subcategory,
                        entry_date, note, created_at, updated_at, version
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        entry["id"],
                        user_id,
                        entry["kind"],
                        entry["amount_cents"],
                        entry["category"],
                        entry["subcategory"],
                        entry["entry_date"],
                        entry["note"],
                        entry["created_at"],
                        entry["updated_at"],
                        entry["version"],
                    ),
                )
                self._insert_audit(
                    connection,
                    user_id=user_id,
                    entry_id=entry_id,
                    tool_name=tool_name,
                    action="created",
                    occurred_at=now,
                    before=None,
                    after=entry,
                )
        return entry

    def get_entry(self, user_id: str, entry_id: str) -> EntryRecord | None:
        with open_connection(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT id, kind, amount_cents, category, subcategory, entry_date,
                       note, created_at, updated_at, deleted_at, version
                FROM entries
                WHERE id = ? AND user_id = ? AND deleted_at IS NULL
                """,
                (entry_id, user_id),
            ).fetchone()
        return _entry_from_row(row) if row is not None else None

    def list_entries(
        self,
        user_id: str,
        start_date: str,
        end_date: str,
        kind: str | None = None,
    ) -> list[EntryRecord]:
        sql = """
            SELECT id, kind, amount_cents, category, subcategory, entry_date,
                   note, created_at, updated_at, deleted_at, version
            FROM entries
            WHERE user_id = ?
              AND deleted_at IS NULL
              AND entry_date >= ?
              AND entry_date < ?
        """
        parameters: list[object] = [user_id, start_date, end_date]
        if kind is not None:
            sql += " AND kind = ?"
            parameters.append(kind)
        sql += " ORDER BY entry_date DESC, created_at DESC"

        with open_connection(self.db_path) as connection:
            rows = connection.execute(sql, parameters).fetchall()
        return [_entry_from_row(row) for row in rows]

    def update_entry(
        self,
        user_id: str,
        entry_id: str,
        expected_version: int,
        changes: Mapping[str, object],
        tool_name: str = "update_entry",
    ) -> EntryRecord | None:
        unknown_fields = set(changes) - self._UPDATE_FIELDS
        if unknown_fields:
            raise ValueError(
                f"Unsupported entry fields: {', '.join(sorted(unknown_fields))}."
            )
        if not changes:
            raise ValueError("At least one field must be provided to update.")

        now = self._now()
        with open_connection(self.db_path) as connection:
            with _write_transaction(connection):
                row = connection.execute(
                    """
                    SELECT id, kind, amount_cents, category, subcategory, entry_date,
                           note, created_at, updated_at, deleted_at, version
                    FROM entries
                    WHERE id = ? AND user_id = ? AND version = ?
                      AND deleted_at IS NULL
                    """,
                    (entry_id, user_id, expected_version),
                ).fetchone()
                if row is None:
                    return None

                before = _entry_from_row(row)
                after: EntryRecord = {
                    **before,
                    **changes,
                    "updated_at": now,
                    "version": before["version"] + 1,
                }
                cursor = connection.execute(
                    """
                    UPDATE entries
                    SET kind = ?, amount_cents = ?, category = ?, subcategory = ?,
                        entry_date = ?, note = ?, updated_at = ?, version = ?
                    WHERE id = ? AND user_id = ? AND version = ?
                      AND deleted_at IS NULL
                    """,
                    (
                        after["kind"],
                        after["amount_cents"],
                        after["category"],
                        after["subcategory"],
                        after["entry_date"],
                        after["note"],
                        after["updated_at"],
                        after["version"],
                        entry_id,
                        user_id,
                        expected_version,
                    ),
                )
                if cursor.rowcount != 1:
                    return None
                self._insert_audit(
                    connection,
                    user_id=user_id,
                    entry_id=entry_id,
                    tool_name=tool_name,
                    action="updated",
                    occurred_at=now,
                    before=before,
                    after=after,
                )
        return after

    def soft_delete_entry(
        self,
        user_id: str,
        entry_id: str,
        expected_version: int,
        tool_name: str = "delete_entry",
    ) -> EntryRecord | None:
        now = self._now()
        with open_connection(self.db_path) as connection:
            with _write_transaction(connection):
                row = connection.execute(
                    """
                    SELECT id, kind, amount_cents, category, subcategory, entry_date,
                           note, created_at, updated_at, deleted_at, version
                    FROM entries
                    WHERE id = ? AND user_id = ? AND version = ?
                      AND deleted_at IS NULL
                    """,
                    (entry_id, user_id, expected_version),
                ).fetchone()
                if row is None:
                    return None

                before = _entry_from_row(row)
                after: EntryRecord = {
                    **before,
                    "deleted_at": now,
                    "updated_at": now,
                    "version": before["version"] + 1,
                }
                cursor = connection.execute(
                    """
                    UPDATE entries
                    SET deleted_at = ?, updated_at = ?, version = ?
                    WHERE id = ? AND user_id = ? AND version = ?
                      AND deleted_at IS NULL
                    """,
                    (
                        now,
                        now,
                        after["version"],
                        entry_id,
                        user_id,
                        expected_version,
                    ),
                )
                if cursor.rowcount != 1:
                    return None
                self._insert_audit(
                    connection,
                    user_id=user_id,
                    entry_id=entry_id,
                    tool_name=tool_name,
                    action="deleted",
                    occurred_at=now,
                    before=before,
                    after=after,
                )
        return after

    def summarize_entries(
        self,
        user_id: str,
        start_date: str,
        end_date: str,
        kind: str | None = None,
    ) -> list[CategorySummary]:
        sql = """
            SELECT kind, category, SUM(amount_cents) AS total_cents,
                   COUNT(*) AS entry_count
            FROM entries
            WHERE user_id = ?
              AND deleted_at IS NULL
              AND entry_date >= ?
              AND entry_date < ?
        """
        parameters: list[object] = [user_id, start_date, end_date]
        if kind is not None:
            sql += " AND kind = ?"
            parameters.append(kind)
        sql += " GROUP BY kind, category ORDER BY kind, category"

        with open_connection(self.db_path) as connection:
            rows = connection.execute(sql, parameters).fetchall()
        return [
            {
                "kind": row["kind"],
                "category": row["category"],
                "total_cents": row["total_cents"],
                "entry_count": row["entry_count"],
            }
            for row in rows
        ]
