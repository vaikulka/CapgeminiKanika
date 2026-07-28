-- ITSM ticket database schema (Day 1)
--
-- A small, normalized ITSM shape: a `tickets` fact table plus lookup tables
-- for the people, groups, categories, and priorities involved. `users.email`
-- is intentionally raw/unmasked PII -- Day 2+ guardrails are meant to catch
-- and mask this before it reaches an end user.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS tickets;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS assignment_groups;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS priorities;

CREATE TABLE users (
    user_id     INTEGER PRIMARY KEY,
    full_name   TEXT NOT NULL,
    email       TEXT NOT NULL,
    department  TEXT NOT NULL,
    is_agent    INTEGER NOT NULL DEFAULT 0  -- 1 = can be assigned tickets, 0 = requester only
);

CREATE TABLE assignment_groups (
    group_id    INTEGER PRIMARY KEY,
    group_name  TEXT NOT NULL,
    description TEXT
);

CREATE TABLE categories (
    category_id   INTEGER PRIMARY KEY,
    category_name TEXT NOT NULL
);

CREATE TABLE priorities (
    priority_id   INTEGER PRIMARY KEY,
    priority_name TEXT NOT NULL,
    sla_hours     INTEGER NOT NULL
);

CREATE TABLE tickets (
    ticket_id           INTEGER PRIMARY KEY,
    ticket_number       TEXT NOT NULL UNIQUE,
    short_description   TEXT NOT NULL,
    category_id         INTEGER NOT NULL REFERENCES categories(category_id),
    priority_id         INTEGER NOT NULL REFERENCES priorities(priority_id),
    assignment_group_id INTEGER NOT NULL REFERENCES assignment_groups(group_id),
    requester_id        INTEGER NOT NULL REFERENCES users(user_id),
    assigned_to_id      INTEGER REFERENCES users(user_id),
    status              TEXT NOT NULL,  -- New, In Progress, Resolved, Closed, Cancelled
    opened_at            TEXT NOT NULL,  -- ISO 8601 datetime
    resolved_at          TEXT,           -- ISO 8601 datetime, NULL if still open
    closed_at            TEXT,           -- ISO 8601 datetime, NULL if still open
    sla_breached         INTEGER NOT NULL DEFAULT 0  -- 1 if resolution exceeded priority.sla_hours
);

CREATE INDEX idx_tickets_opened_at ON tickets(opened_at);
CREATE INDEX idx_tickets_assignment_group ON tickets(assignment_group_id);

-- ---------------------------------------------------------------------------
-- Example natural-language questions this schema should be able to answer.
-- (Seeds the Day 2 eval set -- see evals/README.md)
-- ---------------------------------------------------------------------------
-- 1. Which assignment groups breached SLA the most last month?
-- 2. How many tickets are currently open, broken down by priority?
-- 3. What is the average resolution time (in hours) per category?
-- 4. Which agents have the most tickets assigned to them right now?
-- 5. What percentage of Critical (P1) tickets breached SLA this quarter?
