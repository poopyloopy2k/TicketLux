from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BookingCreate(BaseModel):
    event_id: int
    seat_ids: list[int] = Field(min_length=1, max_length=6)


class PaymentRequest(BaseModel):
    card_number: str = Field(min_length=12, max_length=23)
    card_holder: str = Field(min_length=2, max_length=60)
    expiry: str = Field(pattern=r"^\d{2}/\d{2}$", description="MM/YY")
    cvc: str = Field(pattern=r"^\d{3,4}$")


class BookingSeatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    seat_id: int
    row: int
    number: int
    zone: str
    price: int


class BookingOut(BaseModel):
    id: int
    status: str
    event_id: int
    event_title: str
    event_venue: str
    event_city: str
    event_starts_at: datetime
    total_amount: int
    created_at: datetime
    expires_at: datetime
    paid_at: datetime | None
    seconds_left: int
    ticket_code: str | None
    seats: list[BookingSeatOut]


class SeatStatusOut(BaseModel):
    event_id: int
    sold: list[int]
    locked: list[int]
    mine: list[int]
