from sqlalchemy import (
    Column, Integer, String, Date, DateTime,
    CheckConstraint, Index, func
)
from .database import Base


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    room_id = Column(Integer, nullable=False, index=True)
    check_in = Column(Date, nullable=False)
    check_out = Column(Date, nullable=False)
    status = Column(String(30), nullable=False, default="PENDING")
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("check_out > check_in"),
        Index("ix_booking_room_dates", "room_id", "check_in", "check_out"),
    )
