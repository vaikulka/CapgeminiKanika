---
name: diagnose-eval-failures
description: Procedure for triaging failed NL2SQL eval questions against the semantic catalog. Use whenever an eval run has failures, when the user asks "why did these questions fail", "what's wrong with the eval results", or wants root-cause analysis of bad SQL generation — groups failures by cause (wrong metric, wrong join, wrong filter, misunderstood term) and points to the exact meta_* catalog entry that needs a fix.
---

# Diagnose eval failures

Root-cause analysis for failed NL2SQL eval questions in this repo. The eval harness
(`evals/`) checks whether generated SQL answers a question correctly; when it doesn't,
the fix is almost always a gap in the semantic catalog (`semantics/meta_*` tables) that
`context_builder.py` feeds to the model — not the model itself. This skill is the
procedure for finding that gap.

## Procedure

1. **Read the failed questions.** Pull the failing rows from the eval run (question,
   generated SQL, expected SQL/answer, actual result). If the eval output doesn't already
   separate pass/fail, run the eval and filter to failures first.

2. **Group failures by root cause.** For each failure, classify it into exactly one of:
   - **Wrong metric** — the SQL aggregates or defines a number differently than the
     business means it (e.g. counts tickets instead of computing a rate, or uses the
     wrong column for "resolution time").
   - **Wrong join** — the SQL joins the wrong tables, joins on the wrong columns, or
     misses a join that changes the grain (double-counting, dropped rows from an INNER
     join that should be LEFT).
   - **Wrong filter** — the SQL's WHERE clause doesn't match the question's intent (wrong
     date window, wrong status/priority value, missing a filter the question implied).
   - **Misunderstood term** — the model picked the wrong table/column/metric entirely
     because a business term in the question wasn't recognized (e.g. "breached" not
     mapped to `sla_breached`, or a synonym the team uses isn't in the glossary at all).

   Don't force every failure into one bucket if it's genuinely two problems — split it and
   note both.

3. **For each group, find the exact `meta_*` row responsible.** Inspect
   `db/itsm.db`'s semantic layer (query directly, or read `semantics/semantic_content.py`
   which is the source of truth before `build_semantics.py` loads it) and name precisely:
   - **Wrong metric** → the `meta_metrics` row: `metric_name`, and whether the problem is
     in `sql_fragment` (wrong SQL), `definition` (right SQL but the plain-English
     description misleads the model), or the row is simply missing.
   - **Wrong join** → the `meta_joins` row: `from_table`/`from_column` →
     `to_table`/`to_column`, and whether `on_clause_sql` or `join_type` (INNER vs LEFT) is
     wrong, or the join path is missing entirely.
   - **Wrong filter** → the `meta_column_values` row(s) for the column being filtered
     (`table_name`/`column_name`/`example_value`) — check whether `is_exhaustive` is
     wrongly set, a value is missing, or `value_meaning` is absent/misleading.
   - **Misunderstood term** → the `meta_glossary` row: `term`, and specifically whether
     `synonyms` is missing the phrasing the question used, `definition` is vague, or
     `related_metric`/`related_table`/`related_column` points at the wrong target (or is
     null when it shouldn't be).

   Quote the current value of the relevant field(s) verbatim so the gap is concrete, not
   paraphrased.

4. **Recommend the fix**, scoped to `semantics/semantic_content.py` (never hand-edit
   `db/itsm.db` directly):
   - Wrong/missing metric → add or correct the `meta_metrics` entry (fix `sql_fragment`,
     tighten `definition`, add `example_query`).
   - Wrong/missing join → add or correct the `meta_joins` entry (fix `on_clause_sql` or
     `join_type`).
   - Wrong/missing filter → add or correct `meta_column_values` rows (add the missing
     value, fix `value_meaning`, correct `is_exhaustive`).
   - Misunderstood term → add the missing phrasing to `meta_glossary.synonyms`, or add a
     new glossary row with `related_metric`/`related_table`/`related_column` wired to the
     right target.
   - After editing `semantic_content.py`, the fix must be verified by running
     `python semantics/build_semantics.py` and re-running the failing eval question(s) —
     don't recommend a catalog change without confirming it actually flips the failure.
     (The `build-claude` skill/command in this repo covers making these catalog edits in
     more depth — use it for the actual authoring step once this skill has told you which
     row and field to touch.)

## Output format

Report one block per root-cause group:

```
## <root cause> (N failures)
Questions: <question 1>, <question 2>, ...
Responsible entry: meta_<table> row <key> — field `<field>` currently says: "<verbatim current value>"
Fix: <specific edit to semantic_content.py>
```

Then a short list of any failures that didn't fit these four categories (e.g. a genuine
model reasoning error unrelated to the catalog) — don't force those into a bucket.
