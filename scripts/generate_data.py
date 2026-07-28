"""Generates realistic sample data for the ITSM ticket database.

Pure data generation only -- no database I/O here. `db/build_db.py` imports
this module and handles inserting the rows it returns.

Structural data (names, departments, groups, categories) is generated with a
fixed random seed so every rebuild produces the same shape. Ticket timestamps
are computed relative to `datetime.now()` at generation time, so "last month"
/ "this quarter" style questions always have real data to answer, regardless
of when the database is rebuilt.
"""

import random
from datetime import datetime, timedelta

SEED = 42

FIRST_NAMES = [
    "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Avery",
    "Cameron", "Drew", "Elliot", "Sam", "Quinn", "Reese", "Rowan", "Skyler",
    "Priya", "Wei", "Fatima", "Diego", "Ines", "Kenji", "Olamide", "Zara",
    "Noah", "Emma", "Liam", "Olivia", "Mateo", "Sofia", "Arjun", "Chloe",
]
LAST_NAMES = [
    "Smith", "Johnson", "Patel", "Garcia", "Kim", "Nguyen", "Brown", "Davis",
    "Wilson", "Anderson", "Thomas", "Martin", "Lee", "Walker", "Hall",
    "Allen", "Young", "King", "Wright", "Lopez", "Hill", "Adams", "Baker",
    "Nelson", "Carter", "Mitchell",
]
DEPARTMENTS = [
    "Finance", "Human Resources", "Sales", "Marketing", "Operations",
    "Legal", "Engineering", "Customer Support", "IT",
]

ASSIGNMENT_GROUPS = [
    ("Service Desk", "First line of contact for all incoming tickets"),
    ("Network", "Handles connectivity, VPN, and firewall issues"),
    ("Desktop Support", "Handles laptops, peripherals, and local software"),
    ("Applications", "Handles business application bugs and access issues"),
    ("Database", "Handles database performance and data issues"),
    ("Security", "Handles access control, phishing, and security incidents"),
]

CATEGORIES = [
    "Hardware", "Software", "Network", "Access", "Email", "Account",
    "Printer", "Other",
]

# (name, level, sla_hours)
PRIORITIES = [
    ("P1 - Critical", 1, 4),
    ("P2 - High", 2, 8),
    ("P3 - Moderate", 3, 24),
    ("P4 - Low", 4, 72),
]

STATUSES = ["New", "In Progress", "Resolved", "Closed", "Cancelled"]
# Weighted so most historical tickets are resolved/closed, a few still open.
STATUS_WEIGHTS = [0.05, 0.10, 0.15, 0.65, 0.05]

DESCRIPTION_TEMPLATES = [
    "Cannot connect to {noun}",
    "{noun} is running slow",
    "Request for access to {noun}",
    "{noun} is not responding",
    "Error message when opening {noun}",
    "Need password reset for {noun}",
    "{noun} outage reported",
    "Unable to print from {noun}",
    "New {noun} setup request",
    "Suspicious activity on {noun}",
]
DESCRIPTION_NOUNS = [
    "VPN", "email account", "shared drive", "laptop", "printer", "CRM",
    "payroll system", "Wi-Fi", "Zoom", "database", "ticketing tool",
    "monitor", "docking station", "SharePoint site", "expense app",
]


def generate_users(n=50):
    rng = random.Random(SEED)
    used_emails = set()
    users = []
    for user_id in range(1, n + 1):
        first = rng.choice(FIRST_NAMES)
        last = rng.choice(LAST_NAMES)
        full_name = f"{first} {last}"
        base_email = f"{first.lower()}.{last.lower()}@example.com"
        email = base_email
        suffix = 1
        while email in used_emails:
            email = f"{first.lower()}.{last.lower()}{suffix}@example.com"
            suffix += 1
        used_emails.add(email)
        department = rng.choice(DEPARTMENTS)
        # First 12 users are IT staff and double as assignable agents.
        is_agent = 1 if user_id <= 12 else 0
        if is_agent:
            department = "IT"
        users.append((user_id, full_name, email, department, is_agent))
    return users


def generate_assignment_groups():
    return [
        (group_id, name, description)
        for group_id, (name, description) in enumerate(ASSIGNMENT_GROUPS, start=1)
    ]


def generate_categories():
    return [
        (category_id, name)
        for category_id, name in enumerate(CATEGORIES, start=1)
    ]


def generate_priorities():
    return [
        (priority_id, name, sla_hours)
        for priority_id, (name, _level, sla_hours) in enumerate(PRIORITIES, start=1)
    ]


def generate_tickets(users, groups, categories, priorities, n=1200):
    rng = random.Random(SEED + 1)
    agent_ids = [u[0] for u in users if u[4] == 1]
    requester_ids = [u[0] for u in users]
    group_ids = [g[0] for g in groups]
    category_ids = [c[0] for c in categories]
    # priorities: (priority_id, priority_name, sla_hours)
    priority_choices = [(p[0], p[2]) for p in priorities]

    now = datetime.now()
    window_start = now - timedelta(days=182)  # trailing ~6 months

    tickets = []
    for i in range(1, n + 1):
        ticket_number = f"INC{100000 + i}"
        noun = rng.choice(DESCRIPTION_NOUNS)
        short_description = rng.choice(DESCRIPTION_TEMPLATES).format(noun=noun)
        category_id = rng.choice(category_ids)
        priority_id, sla_hours = rng.choice(priority_choices)
        assignment_group_id = rng.choice(group_ids)
        requester_id = rng.choice(requester_ids)
        assigned_to_id = rng.choice(agent_ids)

        seconds_into_window = rng.randint(0, int((now - window_start).total_seconds()))
        opened_at = window_start + timedelta(seconds=seconds_into_window)

        status = rng.choices(STATUSES, weights=STATUS_WEIGHTS, k=1)[0]

        resolved_at = None
        closed_at = None
        sla_breached = 0

        if status in ("Resolved", "Closed", "Cancelled"):
            # Resolution time: usually within SLA, sometimes well past it.
            if rng.random() < 0.8:
                resolution_hours = rng.uniform(0.25, sla_hours)
            else:
                resolution_hours = rng.uniform(sla_hours * 1.1, sla_hours * 4)
            resolved_at = opened_at + timedelta(hours=resolution_hours)
            if resolved_at > now:
                resolved_at = now
            sla_breached = 1 if resolution_hours > sla_hours else 0
            if status in ("Closed", "Cancelled"):
                closed_at = resolved_at + timedelta(hours=rng.uniform(0, 48))
                if closed_at > now:
                    closed_at = now
        else:
            # Still open: breached if it's already been open longer than the SLA.
            hours_open = (now - opened_at).total_seconds() / 3600
            sla_breached = 1 if hours_open > sla_hours else 0

        tickets.append((
            i,
            ticket_number,
            short_description,
            category_id,
            priority_id,
            assignment_group_id,
            requester_id,
            assigned_to_id,
            status,
            opened_at.isoformat(sep=" ", timespec="seconds"),
            resolved_at.isoformat(sep=" ", timespec="seconds") if resolved_at else None,
            closed_at.isoformat(sep=" ", timespec="seconds") if closed_at else None,
            sla_breached,
        ))
    return tickets
