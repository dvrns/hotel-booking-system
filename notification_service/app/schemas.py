
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    id: int
    event_type: str
    room_id: int
    message: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
