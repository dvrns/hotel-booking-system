import os
import httpx
from fastapi import HTTPException

ROOM_SERVICE_URL = os.getenv(
    "ROOM_SERVICE_URL",
    "http://127.0.0.1:8001"
).rstrip("/")


def reserve_room(booking):
    try:
        response = httpx.post(
            f"{ROOM_SERVICE_URL}/rooms/{booking.room_id}/reserve",
            json={
                "booking_id": booking.id,
                "check_in": str(booking.check_in),
                "check_out": str(booking.check_out)
            },
            timeout=10.0
        )
    except httpx.RequestError as exc:
        raise HTTPException(
            503, "Room Service unavailable"
        ) from exc

    if response.status_code in (400, 404, 409):
        raise HTTPException(
            response.status_code,
            response.json().get("detail", "Reservation failed")
        )

    if not response.is_success:
        raise HTTPException(502, "Room reservation failed")

    return response.json()


def release_room(booking):
    try:
        response = httpx.delete(
            f"{ROOM_SERVICE_URL}/rooms/{booking.room_id}/reservations/{booking.id}",
            timeout=10.0
        )
    except httpx.RequestError as exc:
        raise HTTPException(
            503, "Room Service unavailable"
        ) from exc

    if not response.is_success:
        raise HTTPException(502, "Room release failed")

    return response.json()
