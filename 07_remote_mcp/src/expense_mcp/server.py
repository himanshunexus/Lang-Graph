import json
import logging
import sys
from datetime import date, datetime
from functools import lru_cache
from typing import cast

from fastmcp import FastMCP

from .config import load_settings
from .repo import (
    CategorySummary,
    EntryPayload,
    EntryRecord,
    LedgerRepository,
    SQLiteLedgerRepository,
)
from .taxonomy import TAXONOMY, normalize_category


logging.basicConfig(stream=sys.stderr, level=logging.INFO)

settings = load_settings()
mcp = FastMCP(
    "Expense Tracker Local",
    instructions=(
        "Manage the local user's expense and income ledger. "
        "The user identity is bound by server configuration and is never a tool argument. "
        "Amounts are integer minor currency units; date ranges use ISO dates with an "
        "inclusive start and exclusive end."
    ),
)


@lru_cache(maxsize=1)
def _repository() -> LedgerRepository:
    return SQLiteLedgerRepository(settings.db_path, settings.timezone)


def _validate_date(value: str, field_name: str) -> str:
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid YYYY-MM-DD date.") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field_name} must use YYYY-MM-DD format.")
    return value


def _validate_range(start_date: str, end_date: str) -> tuple[str, str]:
    start = _validate_date(start_date, "start_date")
    end = _validate_date(end_date, "end_date")
    if start >= end:
        raise ValueError("start_date must be earlier than the exclusive end_date.")
    return start, end


def _validate_amount(amount_cents: int) -> None:
    if isinstance(amount_cents, bool) or amount_cents <= 0:
        raise ValueError("amount_cents must be a positive integer.")


def _validate_note(note: str) -> None:
    if len(note) > 2000:
        raise ValueError("note must be 2000 characters or fewer.")


@mcp.resource("expense://taxonomy")
def expense_taxonomy() -> str:
    """Return the canonical expense and income categories."""
    return json.dumps(TAXONOMY, indent=2)


@mcp.tool
def list_categories(kind: str | None = None) -> dict[str, dict[str, tuple[str, ...]]]:
    """List valid categories and subcategories, optionally for expense or income."""
    if kind is None:
        return TAXONOMY
    normalized_kind = kind.strip().casefold()
    if normalized_kind not in TAXONOMY:
        raise ValueError("kind must be 'expense' or 'income'.")
    return {normalized_kind: TAXONOMY[normalized_kind]}


@mcp.tool
def add_entry(
    kind: str,
    amount_cents: int,
    category: str,
    subcategory: str,
    entry_date: str,
    note: str = "",
) -> dict[str, object]:
    """Add an expense or income. Use integer minor currency units and an ISO date."""
    _validate_amount(amount_cents)
    _validate_date(entry_date, "entry_date")
    _validate_note(note)
    normalized_kind = kind.strip().casefold()
    canonical_category, canonical_subcategory = normalize_category(
        normalized_kind,
        category,
        subcategory,
    )
    payload: EntryPayload = {
        "kind": normalized_kind,
        "amount_cents": amount_cents,
        "category": canonical_category,
        "subcategory": canonical_subcategory,
        "entry_date": entry_date,
        "note": note,
    }
    entry = _repository().create_entry(
        settings.user_id,
        payload,
        tool_name="add_entry",
    )
    return {"status": "created", "entry": entry}


@mcp.tool
def list_entries(
    start_date: str,
    end_date: str,
    kind: str | None = None,
) -> list[EntryRecord]:
    """List this user's non-deleted entries in [start_date, end_date)."""
    start, end = _validate_range(start_date, end_date)
    normalized_kind = kind.strip().casefold() if kind is not None else None
    if normalized_kind is not None and normalized_kind not in TAXONOMY:
        raise ValueError("kind must be 'expense' or 'income'.")
    return _repository().list_entries(
        settings.user_id,
        start,
        end,
        normalized_kind,
    )


@mcp.tool
def update_entry(
    entry_id: str,
    expected_version: int,
    kind: str | None = None,
    amount_cents: int | None = None,
    category: str | None = None,
    subcategory: str | None = None,
    entry_date: str | None = None,
    note: str | None = None,
) -> dict[str, object]:
    """Update an owned entry using its current version; returns a generic conflict if unavailable."""
    if expected_version < 1:
        raise ValueError("expected_version must be a positive integer.")

    changes: dict[str, object] = {
        key: value
        for key, value in {
            "kind": kind.strip().casefold() if kind is not None else None,
            "amount_cents": amount_cents,
            "category": category,
            "subcategory": subcategory,
            "entry_date": entry_date,
            "note": note,
        }.items()
        if value is not None
    }
    if not changes:
        raise ValueError("Provide at least one field to update.")

    if amount_cents is not None:
        _validate_amount(amount_cents)
    if entry_date is not None:
        _validate_date(entry_date, "entry_date")
    if note is not None:
        _validate_note(note)

    repository = _repository()
    existing = repository.get_entry(settings.user_id, entry_id)
    if existing is None:
        return {"status": "not_found_or_conflict", "id": entry_id}

    if {"kind", "category", "subcategory"} & changes.keys():
        candidate_kind = cast(str, changes.get("kind", existing["kind"]))
        candidate_category = cast(str, changes.get("category", existing["category"]))
        candidate_subcategory = cast(
            str,
            changes.get("subcategory", existing["subcategory"]),
        )
        canonical_category, canonical_subcategory = normalize_category(
            candidate_kind,
            candidate_category,
            candidate_subcategory,
        )
        changes["kind"] = candidate_kind
        changes["category"] = canonical_category
        changes["subcategory"] = canonical_subcategory

    updated = repository.update_entry(
        settings.user_id,
        entry_id,
        expected_version,
        changes,
        tool_name="update_entry",
    )
    if updated is None:
        return {"status": "not_found_or_conflict", "id": entry_id}
    return {"status": "updated", "entry": updated}


@mcp.tool
def delete_entry(entry_id: str, expected_version: int) -> dict[str, object]:
    """Soft-delete an owned entry using its current version."""
    if expected_version < 1:
        raise ValueError("expected_version must be a positive integer.")
    deleted = _repository().soft_delete_entry(
        settings.user_id,
        entry_id,
        expected_version,
        tool_name="delete_entry",
    )
    if deleted is None:
        return {"status": "not_found_or_conflict", "id": entry_id}
    return {"status": "deleted", "id": entry_id, "version": deleted["version"]}


@mcp.tool
def summarize_entries(
    start_date: str,
    end_date: str,
    kind: str | None = None,
) -> list[CategorySummary]:
    """Summarize this user's non-deleted entries by kind and category."""
    start, end = _validate_range(start_date, end_date)
    normalized_kind = kind.strip().casefold() if kind is not None else None
    if normalized_kind is not None and normalized_kind not in TAXONOMY:
        raise ValueError("kind must be 'expense' or 'income'.")
    return _repository().summarize_entries(
        settings.user_id,
        start,
        end,
        normalized_kind,
    )


def main() -> None:
    mcp.run(transport="stdio")
