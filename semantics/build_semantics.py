"""Builds the semantic layer: creates and populates the meta_* tables.

Usage:
    python semantics/build_semantics.py

Run this *after* python db/build_db.py. It opens the existing db/itsm.db,
drops/recreates only the meta_* tables (from semantics/meta_schema.sql), loads
curated content from semantics/semantic_content.py, and prints row counts.
It never touches tickets/users/assignment_groups/categories/priorities.
"""

import sqlite3
import sys
from pathlib import Path

SEMANTICS_DIR = Path(__file__).resolve().parent
REPO_ROOT = SEMANTICS_DIR.parent
DB_PATH = REPO_ROOT / "db" / "itsm.db"
META_SCHEMA_PATH = SEMANTICS_DIR / "meta_schema.sql"

sys.path.insert(0, str(SEMANTICS_DIR))
import semantic_content  # noqa: E402


def main():
    if not DB_PATH.exists():
        print(f"error: {DB_PATH.relative_to(REPO_ROOT)} not found -- run "
              "python db/build_db.py first.")
        sys.exit(1)

    print(f"Building semantic layer in {DB_PATH.relative_to(REPO_ROOT)} ...")

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    meta_schema_sql = META_SCHEMA_PATH.read_text(encoding="utf-8")
    conn.executescript(meta_schema_sql)
    print("meta_* schema created.")

    conn.executemany(
        "INSERT INTO meta_tables (table_name, description, grain, notes) "
        "VALUES (?, ?, ?, ?)",
        semantic_content.META_TABLES,
    )
    conn.executemany(
        "INSERT INTO meta_columns (table_name, column_name, data_type, is_pk, "
        "is_fk, fk_table, fk_column, description, is_sensitive, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        semantic_content.META_COLUMNS,
    )
    conn.executemany(
        "INSERT INTO meta_column_values (table_name, column_name, example_value, "
        "value_meaning, is_exhaustive) VALUES (?, ?, ?, ?, ?)",
        semantic_content.META_COLUMN_VALUES,
    )
    conn.executemany(
        "INSERT INTO meta_metrics (metric_name, display_name, definition, "
        "sql_type, sql_fragment, example_query, grain, notes) "
        "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        semantic_content.META_METRICS,
    )
    conn.executemany(
        "INSERT INTO meta_glossary (term, synonyms, definition, related_metric, "
        "related_table, related_column) VALUES (?, ?, ?, ?, ?, ?)",
        semantic_content.META_GLOSSARY,
    )
    conn.executemany(
        "INSERT INTO meta_joins (from_table, from_column, to_table, to_column, "
        "join_type, on_clause_sql, description) VALUES (?, ?, ?, ?, ?, ?, ?)",
        semantic_content.META_JOINS,
    )
    conn.commit()

    print("Loaded semantic content:")
    tables = [
        "meta_tables", "meta_columns", "meta_column_values",
        "meta_metrics", "meta_glossary", "meta_joins",
    ]
    for table in tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        print(f"  {table:<20}: {count}")

    conn.close()
    print("Done.")


if __name__ == "__main__":
    main()
