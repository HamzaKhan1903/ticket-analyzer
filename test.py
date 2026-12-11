import logging
import json
from datetime import datetime
import csv
import sys

logging.basicConfig(
    filename="ticket_analyzer.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

FILE_NAME = "testfile.csv"
SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
VALID_PRIORITIES = set(SLA_HOURS)
VALID_STATUSES = {"Open", "In Progress", "Resolved", "Closed"}
REQUIRED_COLUMNS = {"ticket_id", "created_at", "category", "priority", "status", "assigned_to", "resolution_hours"}
OPEN_STATUSES = {"Open", "In Progress"}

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
logging.info(f"Run started: '{FILE_NAME}'")
if not FILE_NAME.endswith(".csv"):
    logging.error(f"Invalid extension for '{FILE_NAME}' expected a .csv file")
    sys.exit(f"Invalid extension for '{FILE_NAME}' expected a .csv file")
try:
    with open(FILE_NAME, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            header_message = (f"Blank file no columns found in '{FILE_NAME}'")
            logging.error(header_message)
            sys.exit(header_message)
        missing_column = REQUIRED_COLUMNS - set(reader.fieldnames)
        if missing_column:
            missing_column_message = (f" Missing required columns: {missing_column} ")
            logging.error(missing_column_message)
            sys.exit(missing_column_message)
        for row in reader:
            reason = validate_row(row, seen_ids)
            if reason:
                logging.warning(f"{row['ticket_id']} skipped: {reason}")
                skipped += 1
            else:
                seen_ids.add(row["ticket_id"])
                valid.append(row)
except FileNotFoundError:
    logging.error(f"File not found: '{FILE_NAME}' does not exist.")
    sys.exit(f"File not found: '{FILE_NAME}' does not exist.")   
if not valid:
    if skipped == 0:
        logging.error(f"No data rows in '{FILE_NAME}'")
        sys.exit(f"No data rows in '{FILE_NAME}'")
    else:
        logging.error(f"All the rows in '{FILE_NAME}' are invalid")
        sys.exit(f"check the log file all the {skipped} rows in '{FILE_NAME}' are invalid")
logging.info(f"Run finished: '{FILE_NAME}'")        
print(f"{len(valid)} valid and {skipped} skipped tickets.")


category_count = {}

for ticket in valid:
    cat = ticket["category"]
    print(cat)
    

print(cat)
# Output: {'Access': 1, 'Hardware': 1}
category_count = {}
priority_count = {}
status_count = {}

'''for ticket in valid:
    cat = ticket["category"]
    category_count[cat] = category_count.get(cat, 0) + 1

    p = ticket["priority"].strip().upper()
    priority_count[p] = priority_count.get(p, 0) +1

    stat = ticket["status"]
    status_count[stat] = status_count.get(stat, 0) +1'''
def count_by_field(tickets: list, field: str) -> dict:
    count = {}
    for ticket in tickets:
        value = ticket[field]
        count[value] = count.get(value, 0) + 1
    return count


unassigned_ids = []
for ticket in valid:
    if ticket["status"] in OPEN_STATUSES and not ticket["assigned_to"].strip():
        unassigned_ids.append(ticket["ticket_id"])
print(f"There are '{len(unassigned_ids)}' tickets in Open and In progress state that are unassigned")
print(f"Here is the list of unassigned tickets: {unassigned_ids}")

print(category_count.items())