
from sqlalchemy import (
    String, Integer, ForeignKey, Numeric,
    Date, UniqueConstraint, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


class Hotel(Base):
    __tablename__ = "hotels"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))

    rooms: Mapped[list["Room"]] = relationship(
        back_populates="hotel",
        cascade="all, delete-orphan"
    )


class Room(Base):
    __tablename__ = "rooms"

    id: Mapped[int] = mapped_column(primary_key=True)
    hotel_id: Mapped[int] = mapped_column(
        ForeignKey("hotels.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    room_number: Mapped[str] = mapped_column(String(20), nullable=False)
    room_type: Mapped[str] = mapped_column(String(50), nullable=False)
    price_per_night: Mapped[float] = mapped_column(Numeric(10, 2))
    capacity: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False
    )

    hotel: Mapped["Hotel"] = relationship(back_populates="rooms")

    availability: Mapped[list["RoomAvailability"]] = relationship(
        back_populates="room",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint(
            "hotel_id", "room_number",
            name="uq_hotel_room_number"
        ),
        Index("ix_room_type_capacity", "room_type", "capacity"),
    )



class RoomAvailability(Base):
    __tablename__ = "room_availability"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    room_id: Mapped[int] = mapped_column(
        ForeignKey("rooms.id", ondelete="CASCADE"),
        nullable=False
    )

    date: Mapped[Date] = mapped_column(
        Date,
        primary_key=True,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="available",
        nullable=False
    )

    booking_id: Mapped[int | None] = mapped_column(
        Integer, nullable=True, index=True
    )

    room: Mapped["Room"] = relationship(
        back_populates="availability"
    )

    __table_args__ = (
        UniqueConstraint(
            "room_id", "date",
            name="uq_room_availability_date"
        ),
        Index(
            "ix_availability_date_status",
            "date", "status"
        ),
    )
