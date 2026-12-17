from .kafka_producer import publish_event
from .room_client import reserve_room, release_room
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .models import Booking
from .schemas import BookingCreate, BookingResponse


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Booking Service", lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "ok", "service": "booking"}


@app.post("/bookings", response_model=BookingResponse, status_code=201)
def create_booking(data: BookingCreate, db: Session = Depends(get_db)):
    booking = Booking(**data.model_dump(), status="PENDING")
    db.add(booking)
    db.commit()
    db.refresh(booking)

    try:
        reserve_room(booking)
    except HTTPException:
        booking.status = "REJECTED"
        db.commit()
        raise

    publish_event("booking.created", {
        "event_type": "BookingCreated",
        "booking_id": booking.id,
        "room_id": booking.room_id,
        "user_id": booking.user_id,
        "check_in": str(booking.check_in),
        "check_out": str(booking.check_out)
    })
    return booking


@app.get("/bookings", response_model=list[BookingResponse])
def get_bookings(
    offset: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    return db.query(Booking).order_by(Booking.id).offset(
        max(0, offset)
    ).limit(min(100, max(1, limit))).all()


@app.get("/bookings/{booking_id}", response_model=BookingResponse)
def get_booking(booking_id: int, db: Session = Depends(get_db)):
    booking = db.get(Booking, booking_id)
    if not booking:
        raise HTTPException(404, "Booking not found")
    return booking


@app.patch("/bookings/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(booking_id: int, db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(
        Booking.id == booking_id
    ).with_for_update().first()

    if not booking:
        raise HTTPException(404, "Booking not found")

    if booking.status == "CANCELLED":
        return booking

    if booking.status == "CONFIRMED":
        raise HTTPException(409, "Paid booking requires refund")

    release_room(booking)

    booking.status = "CANCELLED"
    db.commit()
    db.refresh(booking)
    return booking
