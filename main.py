import logging
import json
from datetime import datetime
import csv

logging.basicConfig(
    filename="ticket_analyzer.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)


SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
VALID_PRIORITIES = set(SLA_HOURS)
VALID_STATUSES = {"Open", "In Progress", "Resolved", "Closed"}
REQUIRED_COLUMNS = {"ticket_id", "created_at", "category", "priority", "status", "assigned_to", "resolution_hours"}

# 1. DEFINE the checker (nothing runs yet)
# Here we have all row level checkers - id, date,status, category, hours
def validate_row(row: dict, seen_ids: set) -> str | None:
    if row["ticket_id"] == "":
        return "***missing ticket id***"
    if row["ticket_id"] in seen_ids:
        return "duplicate ticket id"
    try:
        datetime.strptime(row["created_at"], "%Y-%m-%d %H:%M")
    except ValueError:
        return "bad date format"
    if row["category"] == "":
            return "***missing category***"
    priority = row["priority"].strip().upper()
    if priority not in VALID_PRIORITIES:
        return "Undefined priority"
    status = row["status"].strip()
    if status not in VALID_STATUSES:
        return "Undefined status"
    if status in {"Resolved", "Closed"}:
        if row["resolution_hours"] == "":
            return "Missing hours"
        try:
            hours = float(row["resolution_hours"])
        except ValueError:
            return "Invalid hours"
        if hours < 0:
            return "Invalid hours"
    else:
        if row["resolution_hours"] != "":
            return "Open and In Progress tickets must have empty hours"
    return None
    


# 2. OPEN the file, LOOP, and CALL the checker for each row
seen_ids = set()
valid = []
skipped = 0

with open("tickets.csv", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        reason = validate_row(row, seen_ids)
        if reason:
            logging.warning(f"{row['ticket_id']} skipped: {reason}")
            skipped += 1
        else:
            seen_ids.add(row["ticket_id"])
            valid.append(row)
        
    print(f"{len(valid)} valid and {skipped} skipped tickets ")