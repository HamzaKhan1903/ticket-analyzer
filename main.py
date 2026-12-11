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

FILE_NAME = "tickets.csv"
SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
VALID_PRIORITIES = set(SLA_HOURS)
VALID_STATUSES = {"Open", "In Progress", "Resolved", "Closed"}
REQUIRED_COLUMNS = {"ticket_id", "created_at", "category", "priority", "status", "assigned_to", "resolution_hours"}
OPEN_STATUSES = {"Open", "In Progress"}
HIGH_PRIORITY = {"P1", "P2"}
CLOSED_STATUSES = {"Resolved", "Closed"}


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
    if status in CLOSED_STATUSES:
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

# Function for counting the valid tickets by fields/headers
def count_by_field(tickets: list, field: str) -> dict:
    count = {}
    for ticket in tickets:
        value = ticket[field]
        count[value] = count.get(value, 0) + 1
    return count
# Fucntion for sorting a dictionary in the list
def get_created(ticket):
    return ticket["created_at"]

def main():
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
                missing_column_message = (f"Missing required columns: {missing_column}")
                logging.error(missing_column_message)
                sys.exit(missing_column_message)
            for row in reader:
                reason = validate_row(row, seen_ids)
                if reason:
                    logging.warning(f"{row['ticket_id']} skipped: {reason}")
                    skipped += 1
                else:
                    seen_ids.add(row["ticket_id"])
                    row["priority"] = row["priority"].strip().upper()
                    row["status"] = row["status"].strip()
                    if row["status"] in CLOSED_STATUSES:
                        row["resolution_hours"] = float(row["resolution_hours"])
                    else:
                        row["resolution_hours"] = None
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
    logging.info(f"Run finished: {len(valid)} valid and {skipped} skipped tickets in '{FILE_NAME}'")        
    #print(f"{len(valid)} valid and {skipped} skipped tickets.")

    #total valid tickets in the queue
    total_tickets = len(valid)
    total_in_file = len(valid) + skipped

    category_count = count_by_field(valid, "category")
    priority_count = count_by_field(valid, "priority")
    status_count = count_by_field(valid, "status")

    print(f"Volume of tickets by category is {category_count}")
    print(f"Volume of tickets by priority is {priority_count}")
    print(f"Volume of tickets by status is {status_count}")
    print(f"Total in file: {total_in_file} ({total_tickets} valid tickets and {skipped} skipped tickets.)")

    # section 4 unassigned and open or in progress tickets 
    unassigned_ids = []
    for ticket in valid:
        if ticket["status"] in OPEN_STATUSES and not ticket["assigned_to"].strip():
            unassigned_ids.append(ticket["ticket_id"])
    print(f"There are {len(unassigned_ids)} tickets in Open and In progress state that are unassigned\nList of unassigned tickets: {unassigned_ids}")

    # section 5 high priority open tickets
    high_priority_ids = []
    open_high_priority = []
    for ticket in valid:
        if ticket["status"] in OPEN_STATUSES and ticket["priority"] in HIGH_PRIORITY:
            open_high_priority.append(ticket)
            high_priority_ids.append(ticket["ticket_id"])
    high_priority_count = count_by_field(open_high_priority, "priority")
    print(f"Here are open high priority tickets - P1: {high_priority_count.get('P1', 0)}, P2: {high_priority_count.get('P2', 0)}\nList of ticket ids: {high_priority_ids}")

    open_tickets = []
    for ticket in valid:
        if ticket["status"] in OPEN_STATUSES:
            open_tickets.append(ticket)
    open_tickets = sorted(open_tickets, key=get_created)
    oldest_five = open_tickets[:5]
    print("Oldest open tickets:")
    for ticket in oldest_five:
        print(f"{ticket['ticket_id']}  created {ticket['created_at']}")

    # section 7 SLA breaches (resolved and closed tickets only)
    breaches = []
    for ticket in valid:
        if ticket["status"] in CLOSED_STATUSES:
            hours_taken = ticket["resolution_hours"]
            limit = SLA_HOURS[ticket["priority"]]
            if hours_taken > limit:
                breaches.append({
                    "ticket_id": ticket["ticket_id"],
                    "hours_over": hours_taken - limit
                })

    print(f"SLA breaches: {len(breaches)}")
    for breach in breaches:
        print(f"{breach['ticket_id']} breached by {breach['hours_over']} hours")     
            
    oldest_for_report = []
    for ticket in oldest_five:
        oldest_for_report.append({
            "ticket_id": ticket["ticket_id"],
            "created_at": ticket["created_at"],
            "priority": ticket["priority"]
        })

    report = {"total_valid_tickets": total_tickets, "total_tickets_in_file": total_in_file, "skipped_tickets": skipped, 
            "count_by_category": category_count, "count_by_priority": priority_count, "count_by_status": status_count, 
            "unassigned_tickets": unassigned_ids, "high_priority_tickets": high_priority_ids, 
            "high_priority_ticket_count": high_priority_count, "oldest_tickets":oldest_for_report, "breached_tickets": breaches}
    with open("report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    with open("report.txt", "w", encoding="utf-8") as f:
        print("***Ticket report***", file=f)
        print(f"Total tickets in file: {total_in_file} ({total_tickets} valid tickets and {skipped} skipped tickets.)\n", file=f)
        print("Tickets by category:", file=f)
        for category, count in category_count.items():
            print(f" {category}: {count}", file=f)
        print(file=f )
        print("Tickets by priority:", file=f)
        for priority, count in priority_count.items():
            print(f" {priority}: {count}", file=f)
        print(file=f )
        print("Tickets by status:", file=f)
        for status, count in status_count.items():
            print(f" {status}: {count}", file=f)
        print(f"\nThere are {len(unassigned_ids)} tickets in Open and In progress state that are unassigned\nList of unassigned tickets: {unassigned_ids}", file=f)
        print(f"\nHere are open high priority tickets - P1: {high_priority_count.get('P1', 0)}, P2: {high_priority_count.get('P2', 0)}\nList of ticket ids: {high_priority_ids}", file=f)
        print("\nFor oldest open ticket:", file=f)
        for ticket in oldest_for_report:
            print(f"Ticket_id: {ticket['ticket_id']} created at {ticket['created_at']} with priority {ticket['priority']}", file=f)
        print(f"\nSLA breaches: {len(breaches)}", file=f)
        for breach in breaches:
            print(f"{breach['ticket_id']} breached by {breach['hours_over']} hours", file=f)
if __name__ == "__main__":
    main()


