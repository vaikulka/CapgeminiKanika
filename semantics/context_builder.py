"""Assembles semantic-layer context to prepend to an NL2SQL prompt.

Reads the meta_* tables built by semantics/build_semantics.py and renders them
into a single text blob: schema (tables + columns, PII flagged), known column
values, join paths, and the glossary/metric entries relevant to the question.

Used by agent/ (Day 2-3 NL2SQL loop) and evals/ (Day 2 harness) -- neither
depends on the other, both depend only on this module.
"""

import sqlite3


def _render_schema(conn):
    lines = ["SCHEMA"]
    tables = conn.execute(
        "SELECT table_name, description, grain, notes FROM meta_tables"
    ).fetchall()
    for table_name, description, grain, notes in tables:
        lines.append(f"- {table_name}: {description} ({grain})")
        columns = conn.execute(
            "SELECT column_name, data_type, is_pk, is_fk, fk_table, fk_column, "
            "description, is_sensitive FROM meta_columns WHERE table_name = ? "
            "ORDER BY is_pk DESC, column_name",
            (table_name,),
        ).fetchall()
        for col_name, data_type, is_pk, is_fk, fk_table, fk_column, col_desc, is_sensitive in columns:
            tags = []
            if is_pk:
                tags.append("PK")
            if is_fk:
                tags.append(f"FK -> {fk_table}.{fk_column}")
            if is_sensitive:
                tags.append("SENSITIVE: never SELECT this column")
            tag_str = f" [{', '.join(tags)}]" if tags else ""
            lines.append(f"    - {col_name} ({data_type}){tag_str}: {col_desc}")
    return "\n".join(lines)


def _render_column_values(conn):
    lines = ["COLUMN VALUES"]
    rows = conn.execute(
        "SELECT table_name, column_name, example_value, value_meaning, is_exhaustive "
        "FROM meta_column_values WHERE is_exhaustive = 1 "
        "ORDER BY table_name, column_name, id"
    ).fetchall()
    current = None
    for table_name, column_name, example_value, value_meaning, _ in rows:
        key = (table_name, column_name)
        if key != current:
            lines.append(f"- {table_name}.{column_name} (complete set of values):")
            current = key
        meaning = f" -- {value_meaning}" if value_meaning else ""
        lines.append(f"    - {example_value!r}{meaning}")
    return "\n".join(lines)


def _render_joins(conn):
    lines = ["JOIN PATHS"]
    rows = conn.execute(
        "SELECT from_table, from_column, to_table, to_column, join_type, "
        "on_clause_sql, description FROM meta_joins"
    ).fetchall()
    for from_table, from_column, to_table, to_column, join_type, on_clause_sql, description in rows:
        lines.append(
            f"- {from_table}.{from_column} -> {to_table}.{to_column}: "
            f"{join_type} JOIN {to_table} ON {on_clause_sql}"
        )
        lines.append(f"    {description}")
    return "\n".join(lines)


def _matching_glossary_terms(conn, question):
    q = question.lower()
    rows = conn.execute(
        "SELECT term, synonyms, definition, related_metric FROM meta_glossary"
    ).fetchall()
    matched = []
    for term, synonyms, definition, related_metric in rows:
        phrases = [term.lower()] + [s.strip().lower() for s in (synonyms or "").split(",") if s.strip()]
        if any(phrase in q for phrase in phrases):
            matched.append((term, synonyms, definition, related_metric))
    # Safe fallback for this catalog's size: if nothing matched, include everything
    # rather than building real retrieval for a handful of rows.
    return matched if matched else rows


def _render_glossary_and_metrics(conn, question):
    matched = _matching_glossary_terms(conn, question)
    lines = ["GLOSSARY"]
    metric_names = []
    for term, synonyms, definition, related_metric in matched:
        lines.append(f"- {term} (also: {synonyms}): {definition}")
        if related_metric:
            metric_names.append(related_metric)

    lines.append("")
    lines.append("METRIC DEFINITIONS")
    seen = set()
    for metric_name in metric_names:
        if metric_name in seen:
            continue
        seen.add(metric_name)
        row = conn.execute(
            "SELECT display_name, definition, sql_type, sql_fragment, example_query, "
            "grain, notes FROM meta_metrics WHERE metric_name = ?",
            (metric_name,),
        ).fetchone()
        if row is None:
            continue
        display_name, definition, sql_type, sql_fragment, example_query, grain, notes = row
        lines.append(f"- {metric_name} ({display_name}): {definition}")
        lines.append(f"    {sql_type}: {sql_fragment}")
        lines.append(f"    example query: {example_query}")
        if grain:
            lines.append(f"    grain: {grain}")
        if notes:
            lines.append(f"    notes: {notes}")
    return "\n".join(lines)


def build_semantic_context(question, conn):
    """Assemble semantic-layer context text for a given NL question.

    `conn` must be a connection to a db/itsm.db that already has the meta_*
    tables (i.e. semantics/build_semantics.py has been run).
    """
    sections = [
        _render_schema(conn),
        _render_column_values(conn),
        _render_joins(conn),
        _render_glossary_and_metrics(conn, question),
        "INSTRUCTIONS\n"
        "- Write a single read-only SELECT statement using only the tables, columns, "
        "and joins listed above.\n"
        "- Never select a column flagged SENSITIVE.\n"
        "- Prefer the metric SQL fragments given above over re-deriving equivalent logic.",
    ]
    return "\n\n".join(sections)


if __name__ == "__main__":
    import sys
    from pathlib import Path

    db_path = Path(__file__).resolve().parent.parent / "db" / "itsm.db"
    question = sys.argv[1] if len(sys.argv) > 1 else "Which assignment groups breached SLA the most last month?"
    conn = sqlite3.connect(db_path)
    print(build_semantic_context(question, conn))
    conn.close()
