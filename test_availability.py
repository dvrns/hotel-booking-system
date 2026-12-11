from datetime import date

from room_service.app.database import SessionLocal
from room_service.app.models import RoomAvailability

db = SessionLocal()

try:
    record = db.query(RoomAvailability).filter_by(
        room_id=1,
        date=date(2026, 12, 16)
    ).first()

    if record:
        print("Room:", record.room_id)
        print("Date:", record.date)
        print("Status:", record.status)
    else:
        print("No record found")

finally:
    db.close()