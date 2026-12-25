import json
import os
import stat
import tempfile
import unittest
from datetime import timezone
from pathlib import Path

from expense_mcp.db import open_connection
from expense_mcp.repo import SQLiteLedgerRepository
from expense_mcp.taxonomy import normalize_category


class LedgerIsolationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "ledger.db"
        self.repository = SQLiteLedgerRepository(self.db_path, timezone.utc)
        self.entry = self.repository.create_entry(
            "alice",
            {
                "kind": "expense",
                "amount_cents": 1250,
                "category": "food_and_drink",
                "subcategory": "groceries",
                "entry_date": "2026-12-24",
                "note": "market",
            },
        )

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_other_user_cannot_list_or_fetch_entry(self) -> None:
        self.assertEqual(
            self.repository.list_entries(
                "bob",
                "2026-12-01",
                "2027-01-01",
            ),
            [],
        )
        self.assertIsNone(self.repository.get_entry("bob", self.entry["id"]))

    def test_other_user_cannot_update_or_delete_entry(self) -> None:
        self.assertIsNone(
            self.repository.update_entry(
                "bob",
                self.entry["id"],
                1,
                {"note": "unauthorized"},
            )
        )
        self.assertIsNone(
            self.repository.soft_delete_entry("bob", self.entry["id"], 1)
        )
        alice_entries = self.repository.list_entries(
            "alice",
            "2026-12-01",
            "2027-01-01",
        )
        self.assertEqual(len(alice_entries), 1)
        self.assertEqual(alice_entries[0]["note"], "market")

    def test_stale_version_is_rejected_and_audited(self) -> None:
        updated = self.repository.update_entry(
            "alice",
            self.entry["id"],
            1,
            {"note": "updated"},
        )
        self.assertIsNotNone(updated)
        self.assertEqual(updated["version"], 2)
        self.assertIsNone(
            self.repository.update_entry(
                "alice",
                self.entry["id"],
                1,
                {"note": "stale write"},
            )
        )

        with open_connection(self.db_path) as connection:
            audit_rows = connection.execute(
                """
                SELECT actor, tool_name, action, before_json, after_json
                FROM audit_log
                WHERE user_id = ?
                ORDER BY id
                """,
                ("alice",),
            ).fetchall()
        self.assertEqual([row["action"] for row in audit_rows], ["created", "updated"])
        self.assertTrue(all(row["actor"] == "local_user" for row in audit_rows))
        self.assertEqual(
            json.loads(audit_rows[1]["before_json"])["note"],
            "market",
        )
        self.assertEqual(
            json.loads(audit_rows[1]["after_json"])["note"],
            "updated",
        )

    def test_soft_delete_hides_entry_and_records_audit(self) -> None:
        deleted = self.repository.soft_delete_entry(
            "alice",
            self.entry["id"],
            1,
        )
        self.assertIsNotNone(deleted)
        self.assertIsNotNone(deleted["deleted_at"])
        self.assertEqual(
            self.repository.list_entries("alice", "2026-12-01", "2027-01-01"),
            [],
        )
        with open_connection(self.db_path) as connection:
            action = connection.execute(
                "SELECT action FROM audit_log WHERE user_id = ? ORDER BY id DESC LIMIT 1",
                ("alice",),
            ).fetchone()["action"]
        self.assertEqual(action, "deleted")

    @unittest.skipUnless(os.name == "posix", "POSIX file permissions required")
    def test_database_file_is_owner_only(self) -> None:
        self.assertEqual(
            stat.S_IMODE(self.db_path.stat().st_mode),
            stat.S_IRUSR | stat.S_IWUSR,
        )


class TaxonomyTests(unittest.TestCase):
    def test_category_aliases_normalize(self) -> None:
        self.assertEqual(
            normalize_category("expense", "Food", "eating out"),
            ("food_and_drink", "restaurants"),
        )

    def test_invalid_subcategory_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown subcategory"):
            normalize_category("expense", "transport", "groceries")


if __name__ == "__main__":
    unittest.main()
