---
description: Rebuild the ITSM database and confirm the project is runnable
argument-hint: [table-name]
---

Rebuild the database, print the row counts for every table, and confirm the project is in a runnable state — report pass or fail plainly.

Optional table name argument: $ARGUMENTS

If an argument is given, after the standard rebuild and row-count check, also run a quick sanity query against that specific table (e.g. `SELECT * FROM <table> LIMIT 5`) and report what you see. If no argument is given, skip this extra step.
