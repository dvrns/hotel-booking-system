import os
import httpx
from fastapi import HTTPException


BOOKING_SERVICE_URL = os.getenv(
    "BOOKING_SERVICE_URL",
    "http://127.0.0.1:8003"
).rstrip("/")


def validate_booking(booking_id: int):
    try:
        response = httpx.get(
            f"{BOOKING_SERVICE_URL}/bookings/{booking_id}",
            timeout=10.0
        )
    except httpx.RequestError as exc:
        raise HTTPException(
            503, "Booking Service unavailable"
        ) from exc

    if response.status_code == 404:
        raise HTTPException(404, "Booking not found")

    if not response.is_success:
        raise HTTPException(502, "Booking validation failed")

    booking = response.json()

    if booking["status"] != "PENDING":
        raise HTTPException(
            409, "Booking is not pending"
        )

    return booking
