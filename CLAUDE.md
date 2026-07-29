# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**What this is:** an **NL2SQL platform over ITSM ticket data**. A service manager types a
plain-English question ("which assignment groups breached SLA most last month?"); the system
writes SQL, runs it **read-only**, and answers in plain English — **with the SQL shown** for trust.

This repo is a **4-day teaching scaffold**: each folder below is filled in on a specific day, and
most are intentionally empty placeholders (each has a `README.md` explaining what goes there and
when). Don't be surprised to find near-empty directories — that's the intended state, not missing
work.

**Build tool vs runtime (keep these separate):**
- We **BUILD** this platform **with Claude Code** — that is the skill being taught.
- The **running app** calls the **OpenAI API** at runtime to generate SQL.

**Stack:** Python 3.11+ · SQLite (swappable to Postgres/Snowflake later) · stdlib where possible.
Only runtime dependency for the spike is the OpenAI SDK (+ python-dotenv for the key) — `sqlite3`
is stdlib and intentionally not in `requirements.txt`.

## Commands

```
pip install -r requirements.txt   # openai + python-dotenv only
cp .env.example .env              # then fill in OPENAI_API_KEY
python db/build_db.py             # (re)builds db/itsm.db from schema.sql + generated sample data, prints row counts
python semantics/build_semantics.py   # populates the meta_* semantic layer tables in db/itsm.db (run after db/build_db.py)
python spike/naive_nl2sql.py "your question"   # Day 1 naive spike (built during the workshop, not yet present)
```

There is no lint/test runner configured yet — none of the current folders contain tests.

## Architecture

**Database (`db/`)** — a small, normalized ITSM shape defined in `db/schema.sql`:
`tickets` is the fact table, referencing four lookup tables — `users`, `assignment_groups`,
`categories`, `priorities`. Notable points for anyone touching this schema:
- `users.email` is **intentionally raw/unmasked PII** — Day 2+ guardrails are meant to detect and
  mask this before it reaches an end user. Don't "fix" this by masking it in the schema/seed data;
  the exposure is the point of the Day 1 spike.
- `priorities.sla_hours` + `tickets.sla_breached` drive all SLA-related questions.
- `db/schema.sql` ends with a comment block of example NL questions the schema should answer —
  this list seeds the Day 2 eval set (`evals/`). Keep it in sync if the schema changes.
- `db/build_db.py` always drops and rebuilds `itsm.db` from scratch (destructive by design — it's
  a generated artifact, gitignored via `*.db`).

**Data generation (`scripts/generate_data.py`)** — pure data generation, no DB I/O; `db/build_db.py`
imports it and does all the `INSERT`s. Two different time strategies are used deliberately:
- Structural data (names, departments, groups) uses a fixed `SEED = 42` so every rebuild produces
  the same shape.
- Ticket timestamps are computed relative to `datetime.now()` at generation time (trailing ~6
  months), so "last month" / "this quarter" style NL questions always have real data to answer
  regardless of when the DB is rebuilt.

**Safety posture the platform will enforce** (aspirational on Day 1, built Day 2+):
read-only · **SELECT-only** · auto-LIMIT · **no raw PII (e.g. emails) in output**. When building
the agent/API layers later, treat these as hard requirements, not nice-to-haves.

**Folder map (which day fills each):**
- `db/`, `scripts/`, `docs/`, `spike/` — Day 1 (this build: schema, data, ERD, naive spike)
- `semantics/` — Day 2 (`meta_*` semantic catalog living inside the DB: metric definitions, table/column descriptions, join hints)
- `evals/` — Day 2 (accuracy set derived from the example questions in `db/schema.sql`)
- `agent/` — Day 2–3 (NL2SQL agent loop: question → semantic context → OpenAI-generated SQL → validate → run read-only → plain-English answer)
- `api/` — Day 3 (FastAPI service, a single `/ask` endpoint: question in, answer + SQL out)
- `ui/` — Day 4 (Streamlit chat-style front end showing answer, SQL, and returned rows)
