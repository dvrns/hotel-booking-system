
from pydantic import BaseModel, ConfigDict, Field
from decimal import Decimal
from datetime import date

class HotelCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    city: str
    address: str
    description: str | None = None


class HotelResponse(HotelCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class RoomCreate(BaseModel):
    hotel_id: int
    room_number: str
    room_type: str
    price_per_night: Decimal = Field(gt=0)
    capacity: int = Field(gt=0)
    status: str = "active"


class RoomResponse(RoomCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)




class RoomReservationRequest(BaseModel):
    check_in: date
    check_out: date
    booking_id: int | None = Field(default=None, gt=0)
