from sqlalchemy import (
    Column, Integer, String, Numeric,
    DateTime, CheckConstraint, func
)
from .database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True)
    booking_id = Column(Integer, nullable=False, unique=True, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String(30), nullable=False)
    idempotency_key = Column(String(100), unique=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("amount > 0"),
    )
