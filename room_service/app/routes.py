
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, and_, func
from sqlalchemy.orm import Session

from .database import get_db
from .models import Hotel, Room, RoomAvailability
from .schemas import (
    HotelCreate,
    HotelResponse,
    RoomCreate,
    RoomResponse,
    RoomReservationRequest
)
from .kafka_producer import publish_event

router = APIRouter()


# ==============================
# HOTEL ENDPOINTS
# ==============================

@router.post("/hotels", response_model=HotelResponse, status_code=201)
def create_hotel(data: HotelCreate, db: Session = Depends(get_db)):

    hotel = Hotel(**data.model_dump())

    db.add(hotel)
    db.commit()
    db.refresh(hotel)

    return hotel


@router.get("/hotels", response_model=list[HotelResponse])
def get_hotels(db: Session = Depends(get_db)):

    return db.scalars(select(Hotel)).all()


# ==============================
# ROOM ENDPOINTS
# ==============================

@router.post("/rooms", response_model=RoomResponse, status_code=201)
def create_room(data: RoomCreate, db: Session = Depends(get_db)):

    hotel = db.get(Hotel, data.hotel_id)

    if not hotel:
        raise HTTPException(
            status_code=404,
            detail="Hotel not found"
        )

    room = Room(**data.model_dump())

    db.add(room)
    db.commit()
    db.refresh(room)

    return room


@router.get(
    "/hotels/{hotel_id}/rooms",
    response_model=list[RoomResponse]
)
def get_hotel_rooms(
    hotel_id: int,
    db: Session = Depends(get_db)
):

    hotel = db.get(Hotel, hotel_id)

    if not hotel:
        raise HTTPException(
            status_code=404,
            detail="Hotel not found"
        )

    return db.scalars(
        select(Room).where(Room.hotel_id == hotel_id)
    ).all()


# ==============================
# ROOM AVAILABILITY SEARCH
# ==============================

@router.get(
    "/rooms/available",
    response_model=list[RoomResponse]
)
def search_available_rooms(
    city: str = Query(min_length=2),
    check_in: date = Query(),
    check_out: date = Query(),
    guests: int = Query(ge=1),
    db: Session = Depends(get_db)
):

    if check_in >= check_out:
        raise HTTPException(
            status_code=400,
            detail="Check-out must be after check-in"
        )

    blocked_dates = Room.availability.any(
        and_(
            RoomAvailability.date >= check_in,
            RoomAvailability.date < check_out,
            RoomAvailability.status != "available"
        )
    )

    query = (
        select(Room)
        .join(Hotel, Room.hotel_id == Hotel.id)
        .where(
            func.lower(Hotel.city) == city.lower(),
            Room.capacity >= guests,
            Room.status == "active",
            ~blocked_dates
        )
    )

    rooms = db.scalars(query).all()

    return rooms


# ==============================
# ROOM RESERVATION + KAFKA EVENT
# ==============================

@router.post("/rooms/{room_id}/reserve")
def reserve_room(
    room_id: int,
    data: RoomReservationRequest,
    db: Session = Depends(get_db)
):

    if data.check_in >= data.check_out:
        raise HTTPException(
            status_code=400,
            detail="Check-out must be after check-in"
        )

    try:
        # Lock the room row during the transaction
        room = db.scalar(
            select(Room)
            .where(Room.id == room_id)
            .with_for_update()
        )

        if not room:
            raise HTTPException(
                status_code=404,
                detail="Room not found"
            )

        if room.status != "active":
            raise HTTPException(
                status_code=400,
                detail="Room is not active"
            )

        # Check existing reservations
        existing_booking = db.scalar(
            select(RoomAvailability).where(
                RoomAvailability.room_id == room_id,
                RoomAvailability.date >= data.check_in,
                RoomAvailability.date < data.check_out,
                RoomAvailability.status != "available"
            ).limit(1)
        )

        if existing_booking:
            raise HTTPException(
                status_code=409,
                detail="Room is already booked for these dates"
            )

        # Add a booked record for every night
        current_date = data.check_in

        while current_date < data.check_out:

            availability = RoomAvailability(
                room_id=room_id,
                date=current_date,
                status="booked",
                booking_id=data.booking_id
            )

            db.add(availability)
            current_date += timedelta(days=1)

        # Save reservation in PostgreSQL
        db.commit()

        # Create event for Kafka
        event = {
            "event_type": "RoomReserved",
            "room_id": room_id,
            "check_in": data.check_in.isoformat(),
            "check_out": data.check_out.isoformat(),
            "status": "booked"
        }

        # Send event to Kafka
        try:
            publish_event("room-events", event)
        except Exception as kafka_error:
            print(f"Kafka publishing failed: {kafka_error}")

        return {
            "message": "Room successfully reserved",
            "room_id": room_id,
            "check_in": data.check_in,
            "check_out": data.check_out,
            "status": "booked"
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise


@router.delete("/rooms/{room_id}/reservations/{booking_id}")
def release_room(
    room_id: int,
    booking_id: int,
    db: Session = Depends(get_db)
):
    room = db.scalar(
        select(Room)
        .where(Room.id == room_id)
        .with_for_update()
    )

    if not room:
        raise HTTPException(404, "Room not found")

    reservations = db.scalars(
        select(RoomAvailability).where(
            RoomAvailability.room_id == room_id,
            RoomAvailability.booking_id == booking_id,
            RoomAvailability.status == "booked"
        )
    ).all()

    released = len(reservations)

    for reservation in reservations:
        db.delete(reservation)

    db.commit()

    return {
        "room_id": room_id,
        "booking_id": booking_id,
        "released_nights": released,
        "status": "released"
    }
