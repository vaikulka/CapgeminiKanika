# semantics/ — the semantic layer

The **semantic layer**: `meta_*` tables (metric definitions, table/column descriptions, glossary,
join hints) that live inside `db/itsm.db` alongside the Day 1 tables and give the NL2SQL agent
context the Day 1 naive spike was missing.

- `meta_schema.sql` — DDL for the six `meta_*` tables (`meta_tables`, `meta_columns`,
  `meta_column_values`, `meta_glossary`, `meta_metrics`, `meta_joins`).
- `semantic_content.py` — hand-curated content for those tables (pure data, no DB I/O), scoped to
  the five example questions at the bottom of `db/schema.sql`.
- `build_semantics.py` — run **after** `python db/build_db.py`; creates/populates the `meta_*`
  tables in the existing `db/itsm.db` without touching the Day 1 tables.
- `context_builder.py` — `build_semantic_context(question, conn)`, which renders the `meta_*` tables
  into a text blob to prepend to an NL2SQL prompt. Used by `agent/` (Day 2-3) and `evals/` (Day 2).

```
python db/build_db.py
python semantics/build_semantics.py
python semantics/context_builder.py "Which assignment groups breached SLA the most last month?"
```
