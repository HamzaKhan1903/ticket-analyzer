from main import validate_row
def test_valid_row():
    row = {"ticket_id": "T-1001", "created_at": "2026-11-02 08:14", "category": "Access", "priority": "P2", "status": "Closed", 
           "assigned_to": "Priya", "resolution_hours": "2.5", "title":"Password reset for finance user"}

    result = validate_row(row, set())
    assert result is None



#T-1001,2026-11-02 08:14,Access,P3,Closed,Priya,2.5,Password reset for finance user
#T-1002,2026-11-02 09:40,Hardware,P2,Closed,Marcus,6,Laptop not powering on