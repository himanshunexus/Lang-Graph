from datetime import datetime
from pathlib import Path

from fastmcp import FastMCP

if __package__:
    from .db_utils import database_connection, validate_iso_date, validate_month
else:
    from db_utils import database_connection, validate_iso_date, validate_month


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "calendar.db"
mcp = FastMCP("Local Calendar")

SEED_EVENTS = [
    ("Morning gym", "2026-12-05", "07:00", 60, "Strength training"),
    ("Study session", "2026-12-10", "18:00", 90, "Cloud certification"),
    ("Weekend cricket", "2026-12-12", "16:00", 120, "Play with friends"),
    ("Dentist appointment", "2026-12-15", "11:30", 45, "Routine check-up"),
    ("Team sync", "2026-12-18", "10:00", 30, "Weekly project update"),
    ("Project review", "2026-12-24", "16:00", 60, "Review project milestones"),
    ("Weekend hangout", "2026-12-26", "17:00", 120, "Meet friends for dinner"),
    ("Certification study", "2026-12-28", "19:00", 90, "Practice exam preparation"),
    ("Year-end planning", "2026-12-30", "14:00", 60, "Plan January priorities"),
]


def initialize_database() -> None:
    with database_connection(DB_PATH) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                event_date TEXT NOT NULL,
                event_time TEXT NOT NULL,
                duration_mins INTEGER NOT NULL CHECK (duration_mins > 0),
                description TEXT NOT NULL DEFAULT ''
            );
            CREATE INDEX IF NOT EXISTS idx_events_date_time
                ON events(event_date, event_time);
            CREATE TABLE IF NOT EXISTS seed_state (
                name TEXT PRIMARY KEY
            );
            """
        )
        count = connection.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        seeded = connection.execute(
            "SELECT 1 FROM seed_state WHERE name = ?",
            ("initial-calendar-2026-v1",),
        ).fetchone()
        if count == 0 and seeded is None:
            connection.executemany(
                """
                INSERT INTO events (
                    title, event_date, event_time, duration_mins, description
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                SEED_EVENTS,
            )
            connection.execute(
                "INSERT INTO seed_state (name) VALUES (?)",
                ("initial-calendar-2026-v1",),
            )


@mcp.tool()
def schedule_event(
    title: str,
    date: str,
    time: str,
    duration_mins: int,
    description: str = "",
) -> dict:
    """Schedule a calendar event using YYYY-MM-DD and HH:MM local time."""
    title = title.strip()
    if not title:
        raise ValueError("Event title cannot be empty.")
    event_date = validate_iso_date(date, "Event date")
    try:
        parsed_time = datetime.strptime(time, "%H:%M")
    except ValueError as exc:
        raise ValueError("Time must use HH:MM 24-hour format.") from exc
    if parsed_time.strftime("%H:%M") != time:
        raise ValueError("Time must use HH:MM 24-hour format.")
    if duration_mins <= 0:
        raise ValueError("Event duration must be greater than zero.")
    with database_connection(DB_PATH) as connection:
        cursor = connection.execute(
            """
            INSERT INTO events (
                title, event_date, event_time, duration_mins, description
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (title, event_date, time, duration_mins, description.strip()),
        )
        return {
            "id": cursor.lastrowid,
            "title": title,
            "date": event_date,
            "time": time,
            "duration_mins": duration_mins,
            "description": description.strip(),
        }


@mcp.tool()
def list_events(date: str = "", month: str = "") -> list[dict]:
    """List events for an exact YYYY-MM-DD date, YYYY-MM month, or all events."""
    if date and month:
        raise ValueError("Provide either date or month, not both.")
    if date:
        date = validate_iso_date(date, "Date")
    month = validate_month(month)
    query = """
        SELECT id, title, event_date AS date, event_time AS time,
               duration_mins, description
        FROM events
        WHERE (? = '' OR event_date = ?)
          AND (? = '' OR substr(event_date, 1, 7) = ?)
        ORDER BY event_date, event_time
    """
    with database_connection(DB_PATH) as connection:
        rows = connection.execute(
            query, (date, date, month, month)
        ).fetchall()
    return [dict(row) for row in rows]


@mcp.tool()
def delete_event(event_id: int) -> dict:
    """Delete a calendar event by its database ID."""
    with database_connection(DB_PATH) as connection:
        cursor = connection.execute("DELETE FROM events WHERE id = ?", (event_id,))
    if cursor.rowcount == 0:
        return {"status": "not_found", "event_id": event_id}
    return {"status": "deleted", "event_id": event_id}


if __name__ == "__main__":
    initialize_database()
    mcp.run(transport="stdio")
