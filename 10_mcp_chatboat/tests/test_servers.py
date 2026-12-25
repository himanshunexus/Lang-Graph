import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from servers import calendar_server, expense_server, math_server


class MCPServerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.data_dir = Path(self.temp_dir.name)

    def test_math_divide_by_zero_has_a_clear_error(self):
        with self.assertRaisesRegex(ValueError, "Cannot divide by zero"):
            math_server.divide(12, 0)

    def test_expense_database_seeds_once_and_filters_november(self):
        database = self.data_dir / "expenses.db"
        with patch.object(expense_server, "DB_PATH", database):
            expense_server.initialize_database()
            november = expense_server.get_expenses("2026-11")
            self.assertEqual(len(november), 7)
            self.assertTrue(
                all(item["date"].startswith("2026-11-") for item in november)
            )

            expense_server.initialize_database()
            with sqlite3.connect(database) as connection:
                count = connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
            self.assertEqual(count, 14)

            expense_server.add_expense(320, "Food", "Test dinner", "2026-12-24")
            added = expense_server.get_expenses("2026-12", "Food")
            self.assertTrue(any(item["note"] == "Test dinner" for item in added))

            with sqlite3.connect(database) as connection:
                connection.execute("DELETE FROM expenses")
            expense_server.initialize_database()
            with sqlite3.connect(database) as connection:
                count = connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
            self.assertEqual(count, 0)

    def test_calendar_database_seeds_once_and_filters_month(self):
        database = self.data_dir / "calendar.db"
        with patch.object(calendar_server, "DB_PATH", database):
            calendar_server.initialize_database()
            december = calendar_server.list_events("", "2026-12")
            self.assertEqual(len(december), 9)
            self.assertEqual(len(calendar_server.list_events("2026-12-24", "")), 1)

            calendar_server.initialize_database()
            with sqlite3.connect(database) as connection:
                count = connection.execute("SELECT COUNT(*) FROM events").fetchone()[0]
            self.assertEqual(count, 9)

            event = calendar_server.schedule_event(
                "Test sync", "2026-12-25", "15:00", 45, "Project follow-up"
            )
            self.assertEqual(event["title"], "Test sync")
            self.assertEqual(
                calendar_server.list_events("2026-12-25", "")[0]["title"],
                "Test sync",
            )


if __name__ == "__main__":
    unittest.main()
