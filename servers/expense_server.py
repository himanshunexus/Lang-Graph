from pathlib import Path

from fastmcp import FastMCP

if __package__:
    from .db_utils import database_connection, validate_iso_date, validate_month
else:
    from db_utils import database_connection, validate_iso_date, validate_month


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "expenses.db"
mcp = FastMCP("Local Expenses")

SEED_EXPENSES = [
    (240.0, "Food", "Lunch at campus", "2026-11-02"),
    (45.0, "Transport", "Metro fare", "2026-11-04"),
    (120.0, "Food", "Coffee and snack", "2026-11-06"),
    (799.0, "Utilities", "Monthly Wi-Fi bill", "2026-11-09"),
    (1499.0, "Study/Tech", "Cloud certification course", "2026-11-12"),
    (110.0, "Transport", "Auto fare", "2026-11-19"),
    (320.0, "Food", "Weekend groceries", "2026-11-28"),
    (260.0, "Food", "Lunch with a friend", "2026-12-01"),
    (50.0, "Transport", "Metro fare", "2026-12-03"),
    (799.0, "Utilities", "Monthly Wi-Fi bill", "2026-12-05"),
    (650.0, "Study/Tech", "Cloud certification book", "2026-12-10"),
    (780.0, "Food", "Weekly groceries", "2026-12-14"),
    (350.0, "Entertainment", "Cricket match snacks", "2026-12-18"),
    (320.0, "Food", "Dinner", "2026-12-23"),
]


def initialize_database() -> None:
    with database_connection(DB_PATH) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL CHECK (amount > 0),
                category TEXT NOT NULL,
                note TEXT NOT NULL DEFAULT '',
                entry_date TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS seed_state (
                name TEXT PRIMARY KEY
            );
            """
        )
        count = connection.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
        seeded = connection.execute(
            "SELECT 1 FROM seed_state WHERE name = ?",
            ("initial-expenses-2026-v1",),
        ).fetchone()
        if count == 0 and seeded is None:
            connection.executemany(
                """
                INSERT INTO expenses (amount, category, note, entry_date)
                VALUES (?, ?, ?, ?)
                """,
                SEED_EXPENSES,
            )
            connection.execute(
                "INSERT INTO seed_state (name) VALUES (?)",
                ("initial-expenses-2026-v1",),
            )


@mcp.tool()
def add_expense(amount: float, category: str, note: str, date: str) -> dict:
    """Add an expense in INR with its category, note, and YYYY-MM-DD date."""
    if amount <= 0:
        raise ValueError("Expense amount must be greater than zero.")
    category = category.strip()
    if not category:
        raise ValueError("Expense category cannot be empty.")
    entry_date = validate_iso_date(date)
    with database_connection(DB_PATH) as connection:
        cursor = connection.execute(
            """
            INSERT INTO expenses (amount, category, note, entry_date)
            VALUES (?, ?, ?, ?)
            """,
            (amount, category, note.strip(), entry_date),
        )
        return {
            "id": cursor.lastrowid,
            "amount": amount,
            "category": category,
            "note": note.strip(),
            "date": entry_date,
            "currency": "INR",
        }


@mcp.tool()
def get_expenses(month: str = "", category: str = "") -> list[dict]:
    """List expenses for YYYY-MM, or all expenses when month is empty."""
    month = validate_month(month)
    query = """
        SELECT id, amount, category, note, entry_date AS date
        FROM expenses
        WHERE (? = '' OR substr(entry_date, 1, 7) = ?)
          AND (? = '' OR lower(category) = lower(?))
        ORDER BY entry_date DESC, id DESC
    """
    with database_connection(DB_PATH) as connection:
        rows = connection.execute(
            query, (month, month, category.strip(), category.strip())
        ).fetchall()
    return [dict(row) for row in rows]


@mcp.tool()
def get_expense_summary(month: str = "") -> dict:
    """Return total INR spend and category totals for a month or all time."""
    month = validate_month(month)
    query = """
        SELECT category, ROUND(SUM(amount), 2) AS total
        FROM expenses
        WHERE (? = '' OR substr(entry_date, 1, 7) = ?)
        GROUP BY category
        ORDER BY category
    """
    with database_connection(DB_PATH) as connection:
        rows = connection.execute(query, (month, month)).fetchall()
    breakdown = {row["category"]: row["total"] for row in rows}
    return {
        "month": month or "all",
        "currency": "INR",
        "total_spend": round(sum(breakdown.values()), 2),
        "category_breakdown": breakdown,
    }


@mcp.tool()
def delete_expense(expense_id: int) -> dict:
    """Delete an expense by its database ID."""
    with database_connection(DB_PATH) as connection:
        cursor = connection.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
    if cursor.rowcount == 0:
        return {"status": "not_found", "expense_id": expense_id}
    return {"status": "deleted", "expense_id": expense_id}


if __name__ == "__main__":
    initialize_database()
    mcp.run(transport="stdio")
