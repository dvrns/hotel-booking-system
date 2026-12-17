from datetime import date, datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator


class BookingCreate(BaseModel):
    user_id: int = Field(gt=0)
    room_id: int = Field(gt=0)
    check_in: date
    check_out: date

    @model_validator(mode="after")
    def validate_dates(self):
        if self.check_out <= self.check_in:
            raise ValueError("Check-out must be after check-in")
        if self.check_in < date.today():
            raise ValueError("Check-in cannot be in the past")
        return self


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    room_id: int
    check_in: date
    check_out: date
    status: str
    created_at: datetime
