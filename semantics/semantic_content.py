"""Curated content for the semantic layer's meta_* tables.

Pure data only -- no database I/O here, mirroring how scripts/generate_data.py
supplies db/build_db.py. semantics/build_semantics.py imports this module and
does all the INSERTs.

Unlike scripts/generate_data.py, this isn't generated -- it's hand-written
documentation-as-data describing the Day 1 schema (db/schema.sql), scoped to
exactly what's needed to answer the five example questions at the bottom of
that file.
"""

# --- meta_tables --------------------------------------------------------
# (table_name, description, grain, notes)
META_TABLES = [
    (
        "users",
        "People who can request tickets or (if they're IT staff) be assigned to work them.",
        "One row = one person.",
        "50 rows; the first 12 user_ids are IT staff and double as assignable agents.",
    ),
    (
        "assignment_groups",
        "Support teams that tickets get routed to for handling.",
        "One row = one support team.",
        "6 rows, static (Service Desk, Network, Desktop Support, Applications, Database, Security).",
    ),
    (
        "categories",
        "The kind of thing a ticket is about.",
        "One row = one category label.",
        "8 rows, static.",
    ),
    (
        "priorities",
        "Priority levels and the SLA (in hours) each one is held to.",
        "One row = one priority level (P1-P4).",
        "4 rows, static. sla_hours is what tickets.sla_breached is computed against.",
    ),
    (
        "tickets",
        "The fact table: every ITSM ticket/incident logged in the system.",
        "One row = one ticket.",
        "~1200 rows, trailing ~6 months from whenever db/build_db.py was last run.",
    ),
]

# --- meta_columns --------------------------------------------------------
# (table_name, column_name, data_type, is_pk, is_fk, fk_table, fk_column,
#  description, is_sensitive, notes)
META_COLUMNS = [
    # users
    ("users", "user_id", "INTEGER", 1, 0, None, None,
     "Unique identifier for a person.", 0, None),
    ("users", "full_name", "TEXT", 0, 0, None, None,
     "Person's display name.", 0, None),
    ("users", "email", "TEXT", 0, 0, None, None,
     "Person's email address.", 1,
     "Raw, unmasked PII -- never SELECT this into a result set."),
    ("users", "department", "TEXT", 0, 0, None, None,
     "The department the person belongs to.", 0,
     "IT staff (agents) always have department = 'IT'."),
    ("users", "is_agent", "INTEGER (0/1)", 0, 0, None, None,
     "1 if this person can be assigned tickets (IT staff), 0 if requester-only.", 0, None),
    # assignment_groups
    ("assignment_groups", "group_id", "INTEGER", 1, 0, None, None,
     "Unique identifier for a support team.", 0, None),
    ("assignment_groups", "group_name", "TEXT", 0, 0, None, None,
     "Name of the support team.", 0, None),
    ("assignment_groups", "description", "TEXT", 0, 0, None, None,
     "What kind of work this team handles.", 0, None),
    # categories
    ("categories", "category_id", "INTEGER", 1, 0, None, None,
     "Unique identifier for a ticket category.", 0, None),
    ("categories", "category_name", "TEXT", 0, 0, None, None,
     "Name of the category (what the ticket is about).", 0, None),
    # priorities
    ("priorities", "priority_id", "INTEGER", 1, 0, None, None,
     "Unique identifier for a priority level.", 0, None),
    ("priorities", "priority_name", "TEXT", 0, 0, None, None,
     "Name of the priority level.", 0, None),
    ("priorities", "sla_hours", "INTEGER", 0, 0, None, None,
     "Number of hours a ticket at this priority is expected to be resolved within.", 0,
     "This is the threshold tickets.sla_breached is computed against."),
    # tickets
    ("tickets", "ticket_id", "INTEGER", 1, 0, None, None,
     "Unique identifier for a ticket.", 0, None),
    ("tickets", "ticket_number", "TEXT", 0, 0, None, None,
     "Human-facing ticket number (e.g. INC100123).", 0, None),
    ("tickets", "short_description", "TEXT", 0, 0, None, None,
     "One-line summary of the ticket.", 0, None),
    ("tickets", "category_id", "INTEGER", 0, 1, "categories", "category_id",
     "Which category this ticket falls under.", 0, None),
    ("tickets", "priority_id", "INTEGER", 0, 1, "priorities", "priority_id",
     "Which priority level this ticket was assigned.", 0, None),
    ("tickets", "assignment_group_id", "INTEGER", 0, 1, "assignment_groups", "group_id",
     "Which support team this ticket is routed to.", 0, None),
    ("tickets", "requester_id", "INTEGER", 0, 1, "users", "user_id",
     "The person who opened/reported this ticket.", 0,
     "Always populated -- every ticket has a requester."),
    ("tickets", "assigned_to_id", "INTEGER", 0, 1, "users", "user_id",
     "The agent currently working this ticket.", 0,
     "Nullable in the schema (unassigned tickets); join with LEFT JOIN."),
    ("tickets", "status", "TEXT", 0, 0, None, None,
     "Current lifecycle state of the ticket.", 0,
     "Enum-like free text, not FK-enforced -- see meta_column_values for the full set."),
    ("tickets", "opened_at", "TEXT (ISO8601 datetime)", 0, 0, None, None,
     "When the ticket was opened/reported.", 0, None),
    ("tickets", "resolved_at", "TEXT (ISO8601 datetime, nullable)", 0, 0, None, None,
     "When the ticket was resolved. NULL if still open.", 0, None),
    ("tickets", "closed_at", "TEXT (ISO8601 datetime, nullable)", 0, 0, None, None,
     "When the ticket was closed. NULL if still open.", 0, None),
    ("tickets", "sla_breached", "INTEGER (0/1)", 0, 0, None, None,
     "1 if this ticket's resolution time exceeded its priority's sla_hours.", 0,
     "Precomputed at data-generation time -- use directly rather than recomputing "
     "from timestamps."),
]

# --- meta_column_values ---------------------------------------------------
# (table_name, column_name, example_value, value_meaning, is_exhaustive)
META_COLUMN_VALUES = [
    ("tickets", "status", "New", "Just opened, not yet worked.", 1),
    ("tickets", "status", "In Progress", "An agent is actively working it.", 1),
    ("tickets", "status", "Resolved", "Work completed; may still be reopened.", 1),
    ("tickets", "status", "Closed", "Resolved and confirmed done; terminal.", 1),
    ("tickets", "status", "Cancelled", "Withdrawn/duplicate; terminal but not resolved work.", 1),
    ("priorities", "priority_name", "P1 - Critical", "Highest urgency, 4-hour SLA. Also called Critical, Sev-1, or Urgent.", 1),
    ("priorities", "priority_name", "P2 - High", "High priority, 8-hour SLA.", 1),
    ("priorities", "priority_name", "P3 - Moderate", "Moderate priority, 24-hour SLA.", 1),
    ("priorities", "priority_name", "P4 - Low", "Low priority, 72-hour SLA.", 1),
    ("categories", "category_name", "Hardware", None, 1),
    ("categories", "category_name", "Software", None, 1),
    ("categories", "category_name", "Network", None, 1),
    ("categories", "category_name", "Access", None, 1),
    ("categories", "category_name", "Email", None, 1),
    ("categories", "category_name", "Account", None, 1),
    ("categories", "category_name", "Printer", None, 1),
    ("categories", "category_name", "Other", None, 1),
    ("assignment_groups", "group_name", "Service Desk", "First line of contact for all incoming tickets.", 1),
    ("assignment_groups", "group_name", "Network", "Handles connectivity, VPN, and firewall issues.", 1),
    ("assignment_groups", "group_name", "Desktop Support", "Handles laptops, peripherals, and local software.", 1),
    ("assignment_groups", "group_name", "Applications", "Handles business application bugs and access issues.", 1),
    ("assignment_groups", "group_name", "Database", "Handles database performance and data issues.", 1),
    ("assignment_groups", "group_name", "Security", "Handles access control, phishing, and security incidents.", 1),
]

# --- meta_metrics ----------------------------------------------------------
# (metric_name, display_name, definition, sql_type, sql_fragment, example_query,
#  grain, notes)
META_METRICS = [
    (
        "sla_breach_rate",
        "SLA breach rate",
        "The percentage of tickets whose resolution time exceeded the SLA hours "
        "for their priority.",
        "aggregate_expr",
        "ROUND(100.0 * SUM(sla_breached) / COUNT(*), 1)",
        "SELECT ag.group_name, SUM(t.sla_breached) AS breaches, "
        "ROUND(100.0 * SUM(t.sla_breached) / COUNT(*), 1) AS breach_rate_pct "
        "FROM tickets t JOIN assignment_groups ag ON t.assignment_group_id = ag.group_id "
        "WHERE t.opened_at >= date('now', 'start of month', '-1 month') "
        "AND t.opened_at < date('now', 'start of month') "
        "GROUP BY ag.group_name ORDER BY breaches DESC;",
        "per assignment_group / per priority / overall",
        "Combine with the last_month_filter or this_quarter_filter fragment to scope by time, "
        "and with a priorities.priority_name filter to scope by priority.",
    ),
    (
        "mttr_hours",
        "MTTR (mean time to resolve, in hours)",
        "Average elapsed time between a ticket being opened and being resolved.",
        "aggregate_expr",
        "AVG((julianday(resolved_at) - julianday(opened_at)) * 24)",
        "SELECT c.category_name, "
        "ROUND(AVG((julianday(t.resolved_at) - julianday(t.opened_at)) * 24), 1) AS mttr_hours "
        "FROM tickets t JOIN categories c ON t.category_id = c.category_id "
        "WHERE t.resolved_at IS NOT NULL GROUP BY c.category_name;",
        "per category / per priority / overall",
        "Only meaningful where resolved_at IS NOT NULL -- filter out still-open tickets first.",
    ),
    (
        "currently_open",
        "Currently open tickets",
        "Tickets that are not yet in a terminal state -- i.e. still need work.",
        "filter",
        "status IN ('New', 'In Progress')",
        "SELECT p.priority_name, COUNT(*) AS open_count "
        "FROM tickets t JOIN priorities p ON t.priority_id = p.priority_id "
        "WHERE t.status IN ('New', 'In Progress') GROUP BY p.priority_name;",
        "per priority / per agent / overall",
        "Group by assigned_to_id (joined to users) instead of priority to answer "
        "'which agents have the most tickets right now'.",
    ),
    (
        "last_month_filter",
        "Opened last month",
        "Restricts to tickets opened during the full prior calendar month.",
        "filter",
        "opened_at >= date('now', 'start of month', '-1 month') "
        "AND opened_at < date('now', 'start of month')",
        "SELECT COUNT(*) AS tickets_opened_last_month FROM tickets "
        "WHERE opened_at >= date('now', 'start of month', '-1 month') "
        "AND opened_at < date('now', 'start of month');",
        "n/a (a filter, not an aggregate)",
        None,
    ),
    (
        "this_quarter_filter",
        "Opened this quarter",
        "Restricts to tickets opened since the start of the current calendar quarter.",
        "filter",
        "opened_at >= date(strftime('%Y', 'now') || '-' || "
        "printf('%02d', ((CAST(strftime('%m', 'now') AS INTEGER) - 1) / 3) * 3 + 1) || '-01')",
        "SELECT ROUND(100.0 * SUM(t.sla_breached) / COUNT(*), 1) AS breach_rate_pct "
        "FROM tickets t JOIN priorities p ON t.priority_id = p.priority_id "
        "WHERE p.priority_name = 'P1 - Critical' "
        "AND t.opened_at >= date(strftime('%Y', 'now') || '-' || "
        "printf('%02d', ((CAST(strftime('%m', 'now') AS INTEGER) - 1) / 3) * 3 + 1) || '-01');",
        "n/a (a filter, not an aggregate)",
        "No upper bound needed -- 'this quarter' always means up through now.",
    ),
]

# --- meta_glossary -----------------------------------------------------------
# (term, synonyms, definition, related_metric, related_table, related_column)
META_GLOSSARY = [
    (
        "SLA breach",
        "breach, missed SLA, blew SLA, violation, breached tickets",
        "A ticket whose resolution time exceeded the SLA hours for its priority.",
        "sla_breach_rate",
        "tickets",
        "sla_breached",
    ),
    (
        "MTTR",
        "mean time to resolve, average resolution time, resolution time",
        "Average elapsed time between opening and resolving a ticket, in hours.",
        "mttr_hours",
        "tickets",
        None,
    ),
    (
        "currently open",
        "open tickets, active tickets, unresolved, right now, currently assigned",
        "Tickets not yet in a terminal state (status is New or In Progress).",
        "currently_open",
        "tickets",
        "status",
    ),
    (
        "last month",
        "previous month, prior month",
        "The full prior calendar month relative to today.",
        "last_month_filter",
        "tickets",
        "opened_at",
    ),
    (
        "this quarter",
        "current quarter, quarter to date, QTD",
        "The current calendar quarter, from its start through today.",
        "this_quarter_filter",
        "tickets",
        "opened_at",
    ),
    (
        "P1",
        "critical, sev-1, sev1, urgent, priority 1, highest priority",
        "The highest-urgency priority level, 4-hour SLA. Stored as "
        "priorities.priority_name = 'P1 - Critical'.",
        None,
        "priorities",
        "priority_name",
    ),
]

# --- meta_joins --------------------------------------------------------------
# (from_table, from_column, to_table, to_column, join_type, on_clause_sql, description)
META_JOINS = [
    (
        "tickets", "category_id", "categories", "category_id",
        "INNER", "t.category_id = c.category_id",
        "Every ticket has a category. Alias tickets as t, categories as c.",
    ),
    (
        "tickets", "priority_id", "priorities", "priority_id",
        "INNER", "t.priority_id = p.priority_id",
        "Every ticket has a priority. Alias tickets as t, priorities as p.",
    ),
    (
        "tickets", "assignment_group_id", "assignment_groups", "group_id",
        "INNER", "t.assignment_group_id = ag.group_id",
        "Every ticket is routed to a support team. Alias tickets as t, assignment_groups as ag.",
    ),
    (
        "tickets", "requester_id", "users", "user_id",
        "INNER", "t.requester_id = requester.user_id",
        "Every ticket has a requester. Alias the users side as `requester` -- when a query also "
        "needs the assigned agent, use two distinct aliases (see the assigned_to_id join below), "
        "never join users once and reuse it for both roles.",
    ),
    (
        "tickets", "assigned_to_id", "users", "user_id",
        "LEFT", "t.assigned_to_id = agent.user_id",
        "The agent working the ticket; assigned_to_id is nullable in the schema (unassigned "
        "tickets), so use LEFT JOIN. Alias the users side as `agent`, distinct from `requester`.",
    ),
]
