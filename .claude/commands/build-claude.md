---
description: Author or update the semantic catalog (meta_* tables) with full column descriptions, synonyms, example values, metric SQL, and join paths
---

Author or update the semantic catalog (the meta_tables) with complete column descriptions,
synonyms, example values, SQL metric definitions, and join paths — always showing the diff for
review.

The catalog lives in `semantics/`:
- `meta_schema.sql` — DDL for `meta_tables`, `meta_columns`, `meta_column_values`, `meta_glossary`,
  `meta_metrics`, `meta_joins`.
- `semantic_content.py` — the curated content for those tables.
- `build_semantics.py` — populates `meta_*` into `db/itsm.db` (run after `python db/build_db.py`).

When adding or updating an entry, make sure each of these is covered where relevant:
- **Column meaning** — a clear, accurate `meta_columns.description` for every column touched.
- **Synonyms** — real terms the team actually uses, captured in `meta_glossary.synonyms` (not just
  buried in a description string) so question-matching in `context_builder.py` can find them.
- **Example values** — representative or exhaustive rows in `meta_column_values` for enum-like
  columns.
- **Metric definitions** — written as literal, composable SQL in `meta_metrics.sql_fragment`, with a
  full runnable `meta_metrics.example_query`.
- **Join paths** — explicit `meta_joins` rows with a literal `on_clause_sql`, especially for any
  non-obvious join (e.g. a table joined to the same target more than once via different FKs).

After editing `semantic_content.py` and/or `meta_schema.sql`, run `python semantics/build_semantics.py`
to rebuild the catalog into `db/itsm.db` and confirm it applies cleanly. Then show the diff of what
changed before reporting done — never report success without it.
