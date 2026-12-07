import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import CATEGORY_LABELS, ZONE_COLORS, ZONE_LABELS
from app.covers import build_cover_svg
from app.database import engine, get_session, init_db
from app.models import Event, Seat
from app.schemas import (
    CategoryOut,
    EventOut,
    FiltersOut,
    SeatMapOut,
    SeatOut,
    ZoneOut,
)
from app.seed import seed_database, shift_past_events

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("event-service")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    await seed_database()
    await shift_past_events()
    yield
    await engine.dispose()


app = FastAPI(
    title="Event Service",
    description="Каталог мероприятий, схемы залов и обложки",
    version="1.0.0",
    docs_url="/api/events/docs",
    openapi_url="/api/events/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "event-service"}


@router.get("/meta/filters", response_model=FiltersOut)
async def get_filters(session: AsyncSession = Depends(get_session)) -> FiltersOut:
    category_rows = (
        await session.execute(select(Event.category, func.count(Event.id)).group_by(Event.category))
    ).all()
    counts = {key: count for key, count in category_rows}
    categories = [
        CategoryOut(key=key, label=label, count=counts.get(key, 0))
        for key, label in CATEGORY_LABELS.items()
        if counts.get(key, 0) > 0
    ]
    cities = (await session.execute(select(Event.city).distinct().order_by(Event.city))).scalars().all()
    min_price = await session.scalar(select(func.min(Event.price_from))) or 0
    max_price = await session.scalar(select(func.max(Seat.price))) or 0
    return FiltersOut(categories=categories, cities=list(cities), min_price=min_price, max_price=max_price)


@router.get("/batch", response_model=list[EventOut])
async def get_batch(
    ids: str = Query(..., description="Идентификаторы через запятую, например 1,2,3"),
    session: AsyncSession = Depends(get_session),
) -> list[Event]:
    try:
        id_list = [int(item) for item in ids.split(",") if item.strip()]
    except ValueError:
        raise HTTPException(status_code=422, detail="ids должен содержать числа через запятую") from None
    if not id_list:
        return []
    result = await session.execute(select(Event).where(Event.id.in_(id_list)))
    events = {event.id: event for event in result.scalars().all()}
    return [events[item] for item in id_list if item in events]


@router.get("/", response_model=list[EventOut])
async def list_events(
    q: str | None = Query(None, description="Поиск по названию, описанию, тегам и площадке"),
    category: str | None = None,
    city: str | None = None,
    min_price: int | None = Query(None, ge=0),
    max_price: int | None = Query(None, ge=0),
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    sort: Literal["date", "price_asc", "price_desc", "popularity"] = "date",
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> list[Event]:
    conditions = []
    if q and q.strip():
        pattern = f"%{q.strip()}%"
        conditions.append(
            or_(
                Event.title.ilike(pattern),
                Event.description.ilike(pattern),
                Event.tags.ilike(pattern),
                Event.venue.ilike(pattern),
            )
        )
    if category:
        conditions.append(Event.category == category)
    if city:
        conditions.append(Event.city == city)
    if min_price is not None:
        conditions.append(Event.price_from >= min_price)
    if max_price is not None:
        conditions.append(Event.price_from <= max_price)
    if date_from is not None:
        conditions.append(Event.starts_at >= date_from)
    if date_to is not None:
        conditions.append(Event.starts_at <= date_to)

    ordering = {
        "date": Event.starts_at.asc(),
        "price_asc": Event.price_from.asc(),
        "price_desc": Event.price_from.desc(),
        "popularity": Event.popularity.desc(),
    }[sort]

    statement = select(Event).where(*conditions).order_by(ordering, Event.id).limit(limit).offset(offset)
    result = await session.execute(statement)
    return list(result.scalars().all())


@router.get("/{event_id}", response_model=EventOut)
async def get_event(event_id: int, session: AsyncSession = Depends(get_session)) -> Event:
    event = await session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    return event


@router.get("/{event_id}/seats", response_model=SeatMapOut)
async def get_seats(event_id: int, session: AsyncSession = Depends(get_session)) -> SeatMapOut:
    event = await session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    result = await session.execute(
        select(Seat).where(Seat.event_id == event_id).order_by(Seat.row, Seat.number)
    )
    seats = list(result.scalars().all())

    zones: dict[str, ZoneOut] = {}
    for seat in seats:
        if seat.zone not in zones:
            zones[seat.zone] = ZoneOut(
                zone=seat.zone,
                label=ZONE_LABELS.get(seat.zone, seat.zone),
                price=seat.price,
                color=ZONE_COLORS.get(seat.zone, "#64748b"),
            )

    return SeatMapOut(
        event_id=event.id,
        rows=event.hall_rows,
        cols=event.hall_cols,
        zones=list(zones.values()),
        seats=[SeatOut.model_validate(seat) for seat in seats],
    )


@router.get("/{event_id}/cover.svg")
async def get_cover(event_id: int, session: AsyncSession = Depends(get_session)) -> Response:
    event = await session.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    svg = build_cover_svg(event.id, event.title, event.category, event.venue, event.city)
    return Response(
        content=svg,
        media_type="image/svg+xml",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@router.post("/{event_id}/view", status_code=204)
async def register_view(event_id: int, session: AsyncSession = Depends(get_session)) -> Response:
    result = await session.execute(
        update(Event).where(Event.id == event_id).values(popularity=Event.popularity + 1)
    )
    await session.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    return Response(status_code=204)


app.include_router(router)
