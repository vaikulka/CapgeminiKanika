-- Semantic layer schema (Day 2)
--
-- `meta_*` tables that live inside db/itsm.db alongside the Day 1 tables and
-- give the NL2SQL agent context the raw schema alone doesn't carry: per-column
-- meaning, a business glossary with synonyms, metric definitions as SQL,
-- example/enum values, and explicit join paths. Populated by
-- semantics/build_semantics.py, which only ever touches these six tables --
-- it never drops or rewrites tickets/users/assignment_groups/categories/priorities.

DROP TABLE IF EXISTS meta_joins;
DROP TABLE IF EXISTS meta_glossary;
DROP TABLE IF EXISTS meta_metrics;
DROP TABLE IF EXISTS meta_column_values;
DROP TABLE IF EXISTS meta_columns;
DROP TABLE IF EXISTS meta_tables;

CREATE TABLE meta_tables (
    table_name   TEXT PRIMARY KEY,
    description  TEXT NOT NULL,
    grain        TEXT NOT NULL,   -- what one row represents
    notes        TEXT
);

CREATE TABLE meta_columns (
    table_name    TEXT NOT NULL REFERENCES meta_tables(table_name),
    column_name   TEXT NOT NULL,
    data_type     TEXT NOT NULL,   -- logical type, e.g. "TEXT (ISO8601 datetime)"
    is_pk         INTEGER NOT NULL DEFAULT 0,
    is_fk         INTEGER NOT NULL DEFAULT 0,
    fk_table      TEXT,            -- REFERENCES meta_tables(table_name), nullable
    fk_column     TEXT,
    description   TEXT NOT NULL,
    is_sensitive  INTEGER NOT NULL DEFAULT 0,  -- 1 = raw PII, never select into results
    notes         TEXT,
    PRIMARY KEY (table_name, column_name)
);

CREATE TABLE meta_column_values (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name      TEXT NOT NULL,
    column_name     TEXT NOT NULL,
    example_value   TEXT NOT NULL,
    value_meaning   TEXT,
    is_exhaustive   INTEGER NOT NULL DEFAULT 0,  -- 1 = complete set of values, not just a sample
    FOREIGN KEY (table_name, column_name) REFERENCES meta_columns(table_name, column_name)
);

CREATE TABLE meta_glossary (
    term            TEXT PRIMARY KEY,
    synonyms        TEXT,           -- comma-separated alternate phrasings
    definition      TEXT NOT NULL,
    related_metric  TEXT REFERENCES meta_metrics(metric_name),
    related_table   TEXT,
    related_column  TEXT
);

CREATE TABLE meta_metrics (
    metric_name     TEXT PRIMARY KEY,
    display_name    TEXT NOT NULL,
    definition      TEXT NOT NULL,               -- plain English
    sql_type        TEXT NOT NULL CHECK (sql_type IN ('aggregate_expr', 'row_expr', 'filter')),
    sql_fragment    TEXT NOT NULL,               -- composable literal SQL snippet
    example_query   TEXT NOT NULL,               -- full runnable SELECT demonstrating it
    grain           TEXT,                        -- e.g. "per assignment_group / per priority / overall"
    notes           TEXT
);

CREATE TABLE meta_joins (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    from_table    TEXT NOT NULL,
    from_column   TEXT NOT NULL,
    to_table      TEXT NOT NULL,
    to_column     TEXT NOT NULL,
    join_type     TEXT NOT NULL DEFAULT 'INNER',  -- INNER or LEFT
    on_clause_sql TEXT NOT NULL,                  -- literal, aliasable ON clause
    description   TEXT NOT NULL
);
