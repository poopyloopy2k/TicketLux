from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    category_label: str
    description: str
    venue: str
    venue_address: str
    layout_type: str
    city: str
    starts_at: datetime
    price_from: int
    image_url: str
    tags: list[str]
    age_limit: int
    popularity: int
    hall_rows: int
    hall_cols: int

    @field_validator("tags", mode="before")
    @classmethod
    def split_tags(cls, value):
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


class SeatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    row: int
    number: int
    zone: str
    price: int


class ZoneOut(BaseModel):
    zone: str
    label: str
    price: int
    color: str


class SeatMapOut(BaseModel):
    event_id: int
    rows: int
    cols: int
    zones: list[ZoneOut]
    seats: list[SeatOut]


class CategoryOut(BaseModel):
    key: str
    label: str
    count: int


class FiltersOut(BaseModel):
    categories: list[CategoryOut]
    cities: list[str]
    min_price: int
    max_price: int
