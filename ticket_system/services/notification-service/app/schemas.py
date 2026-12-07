from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    title: str
    message: str
    booking_id: int | None
    event_id: int | None
    is_read: bool
    created_at: datetime


class UnreadCountOut(BaseModel):
    unread: int
