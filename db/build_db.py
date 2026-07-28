"""Builds the ITSM ticket database: creates the schema and loads sample data.

Usage:
    python db/build_db.py

Creates db/itsm.db from db/schema.sql, populates it with sample data from
scripts/generate_data.py, and prints row counts for each table so you can
confirm there's data to work with.
"""

import sqlite3
import sys
from pathlib import Path

DB_DIR = Path(__file__).resolve().parent
REPO_ROOT = DB_DIR.parent
DB_PATH = DB_DIR / "itsm.db"
SCHEMA_PATH = DB_DIR / "schema.sql"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import generate_data  # noqa: E402


def main():
    print(f"Building ITSM database at {DB_PATH.relative_to(REPO_ROOT)} ...")

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(schema_sql)
    print("Schema created.")

    users = generate_data.generate_users()
    groups = generate_data.generate_assignment_groups()
    categories = generate_data.generate_categories()
    priorities = generate_data.generate_priorities()
    tickets = generate_data.generate_tickets(users, groups, categories, priorities)

    conn.executemany(
        "INSERT INTO users (user_id, full_name, email, department, is_agent) "
        "VALUES (?, ?, ?, ?, ?)",
        users,
    )
    conn.executemany(
        "INSERT INTO assignment_groups (group_id, group_name, description) "
        "VALUES (?, ?, ?)",
        groups,
    )
    conn.executemany(
        "INSERT INTO categories (category_id, category_name) VALUES (?, ?)",
        categories,
    )
    conn.executemany(
        "INSERT INTO priorities (priority_id, priority_name, sla_hours) "
        "VALUES (?, ?, ?)",
        priorities,
    )
    conn.executemany(
        "INSERT INTO tickets (ticket_id, ticket_number, short_description, "
        "category_id, priority_id, assignment_group_id, requester_id, "
        "assigned_to_id, status, opened_at, resolved_at, closed_at, "
        "sla_breached) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        tickets,
    )
    conn.commit()

    print("Loaded sample data:")
    tables = ["users", "assignment_groups", "categories", "priorities", "tickets"]
    for table in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<20}: {count}")

    conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
