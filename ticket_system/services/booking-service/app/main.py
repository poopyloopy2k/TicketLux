import asyncio
import contextlib
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients import fetch_event, fetch_seat_map
from app.config import (
    EXPIRY_SWEEP_SECONDS,
    MAX_SEATS_PER_BOOKING,
    SEAT_LOCK_TTL_SECONDS,
)
from app.database import SessionLocal, engine, get_session, init_db
from app.locks import acquire_seats, redis_client, locked_map, locks_held, lock_value, release_seats
from app.messaging import publisher
from app.models import Booking, BookingSeat, Payment, SoldSeat
from app.payment import charge, normalize_card
from app.schemas import (
    BookingCreate,
    BookingOut,
    BookingSeatOut,
    PaymentRequest,
    SeatStatusOut,
)
from app.security import CurrentUser, optional_user, require_user

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("booking-service")


def aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def parse_dt(value: str) -> datetime:
    return aware(datetime.fromisoformat(value.replace("Z", "+00:00")))


def booking_to_out(booking: Booking) -> BookingOut:
    seconds_left = 0
    if booking.status == "pending":
        delta = aware(booking.expires_at) - datetime.now(timezone.utc)
        seconds_left = max(0, int(delta.total_seconds()))
    seats = sorted(booking.seats, key=lambda seat: (seat.row, seat.number))
    return BookingOut(
        id=booking.id,
        status=booking.status,
        event_id=booking.event_id,
        event_title=booking.event_title,
        event_venue=booking.event_venue,
        event_city=booking.event_city,
        event_starts_at=aware(booking.event_starts_at),
        total_amount=booking.total_amount,
        created_at=aware(booking.created_at),
        expires_at=aware(booking.expires_at),
        paid_at=aware(booking.paid_at),
        seconds_left=seconds_left,
        ticket_code=booking.ticket_code if booking.status == "paid" else None,
        seats=[BookingSeatOut.model_validate(seat) for seat in seats],
    )


def domain_event(event_type: str, booking: Booking, **extra) -> dict:
    payload = {
        "event_type": event_type,
        "booking_id": booking.id,
        "user_id": booking.user_id,
        "user_email": booking.user_email,
        "user_name": booking.user_name,
        "event_id": booking.event_id,
        "event_title": booking.event_title,
        "event_venue": booking.event_venue,
        "event_city": booking.event_city,
        "event_starts_at": aware(booking.event_starts_at).isoformat(),
        "status": booking.status,
        "total_amount": booking.total_amount,
        "ticket_code": booking.ticket_code,
        "seats": [
            {"row": seat.row, "number": seat.number, "zone": seat.zone, "price": seat.price}
            for seat in sorted(booking.seats, key=lambda s: (s.row, s.number))
        ],
        "occurred_at": datetime.now(timezone.utc).isoformat(),
    }
    payload.update(extra)
    return payload


async def release_booking_locks(booking: Booking) -> None:
    await release_seats(
        booking.event_id,
        [seat.seat_id for seat in booking.seats],
        lock_value(booking.user_id, booking.id),
    )


async def get_own_booking(session: AsyncSession, booking_id: int, user: CurrentUser) -> Booking:
    booking = await session.get(Booking, booking_id)
    if booking is None or booking.user_id != user.id:
        raise HTTPException(status_code=404, detail="Бронь не найдена")
    return booking


async def expiry_worker() -> None:
    """Фоновая задача: переводит просроченные брони в статус expired."""
    while True:
        try:
            await asyncio.sleep(EXPIRY_SWEEP_SECONDS)
            async with SessionLocal() as session:
                now = datetime.now(timezone.utc)
                result = await session.execute(
                    select(Booking).where(Booking.status == "pending", Booking.expires_at < now)
                )
                expired = list(result.scalars().all())
                for booking in expired:
                    booking.status = "expired"
                await session.commit()
                for booking in expired:
                    await release_booking_locks(booking)
                    await publisher.publish("booking.expired", domain_event("booking.expired", booking))
                if expired:
                    logger.info("Снято просроченных броней: %s", len(expired))
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            logger.exception("Ошибка в фоновой задаче очистки броней")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    await publisher.connect()
    worker = asyncio.create_task(expiry_worker())
    yield
    worker.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await worker
    await publisher.close()
    await redis_client.aclose()
    await engine.dispose()


app = FastAPI(
    title="Booking Service",
    description="Бронирование мест (Redis Lock), оплата и события RabbitMQ",
    version="1.0.0",
    docs_url="/api/bookings/docs",
    openapi_url="/api/bookings/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "booking-service"}


@router.get("/events/{event_id}/seat-status", response_model=SeatStatusOut)
async def seat_status(
    event_id: int,
    user: CurrentUser | None = Depends(optional_user),
    session: AsyncSession = Depends(get_session),
) -> SeatStatusOut:
    sold = (
        await session.execute(select(SoldSeat.seat_id).where(SoldSeat.event_id == event_id))
    ).scalars().all()
    locks = await locked_map(event_id)
    mine: list[int] = []
    locked: list[int] = []
    for seat_id, value in locks.items():
        if user is not None and value.startswith(f"{user.id}:"):
            mine.append(seat_id)
        else:
            locked.append(seat_id)
    return SeatStatusOut(
        event_id=event_id,
        sold=sorted(sold),
        locked=sorted(locked),
        mine=sorted(mine),
    )


@router.get("/my", response_model=list[BookingOut])
async def my_bookings(
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> list[BookingOut]:
    result = await session.execute(
        select(Booking).where(Booking.user_id == user.id).order_by(Booking.created_at.desc())
    )
    return [booking_to_out(booking) for booking in result.scalars().all()]


@router.post("/", response_model=BookingOut, status_code=201)
async def create_booking(
    data: BookingCreate,
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> BookingOut:
    seat_ids = list(dict.fromkeys(data.seat_ids))
    if len(seat_ids) > MAX_SEATS_PER_BOOKING:
        raise HTTPException(status_code=422, detail=f"Можно выбрать не более {MAX_SEATS_PER_BOOKING} мест")

    event = await fetch_event(data.event_id)
    starts_at = parse_dt(event["starts_at"])
    if starts_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Мероприятие уже прошло")

    seat_map = await fetch_seat_map(data.event_id)
    seats_by_id = {seat["id"]: seat for seat in seat_map["seats"]}
    unknown = [seat_id for seat_id in seat_ids if seat_id not in seats_by_id]
    if unknown:
        raise HTTPException(status_code=404, detail="Одно или несколько мест не найдены в зале")

    # У пользователя может быть только одна активная бронь на мероприятие: прошлую снимаем.
    previous = (
        await session.execute(
            select(Booking).where(
                Booking.user_id == user.id,
                Booking.event_id == data.event_id,
                Booking.status == "pending",
            )
        )
    ).scalars().all()
    for old in previous:
        old.status = "cancelled"
    if previous:
        await session.commit()
        for old in previous:
            await release_booking_locks(old)

    sold = (
        await session.execute(
            select(SoldSeat.seat_id).where(SoldSeat.event_id == data.event_id, SoldSeat.seat_id.in_(seat_ids))
        )
    ).scalars().all()
    if sold:
        raise HTTPException(status_code=409, detail="Некоторые места уже проданы. Выберите другие")

    now = datetime.now(timezone.utc)
    booking = Booking(
        user_id=user.id,
        user_email=user.email,
        user_name=user.name or user.email,
        event_id=data.event_id,
        event_title=event["title"],
        event_venue=event["venue"],
        event_city=event["city"],
        event_starts_at=starts_at,
        status="pending",
        total_amount=sum(seats_by_id[seat_id]["price"] for seat_id in seat_ids),
        created_at=now,
        expires_at=now + timedelta(seconds=SEAT_LOCK_TTL_SECONDS),
        seats=[
            BookingSeat(
                seat_id=seat_id,
                row=seats_by_id[seat_id]["row"],
                number=seats_by_id[seat_id]["number"],
                zone=seats_by_id[seat_id]["zone"],
                price=seats_by_id[seat_id]["price"],
            )
            for seat_id in seat_ids
        ],
    )
    session.add(booking)
    await session.flush()

    value = lock_value(user.id, booking.id)
    conflict = await acquire_seats(data.event_id, seat_ids, value, SEAT_LOCK_TTL_SECONDS)
    if conflict:
        await session.rollback()
        seat = seats_by_id[conflict]
        raise HTTPException(
            status_code=409,
            detail=f"Место (ряд {seat['row']}, место {seat['number']}) уже забронировано другим покупателем",
        )

    try:
        await session.commit()
    except Exception:
        await release_seats(data.event_id, seat_ids, value)
        raise

    await publisher.publish("booking.created", domain_event("booking.created", booking))
    return booking_to_out(booking)


@router.get("/{booking_id}", response_model=BookingOut)
async def get_booking(
    booking_id: int,
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> BookingOut:
    return booking_to_out(await get_own_booking(session, booking_id, user))


@router.post("/{booking_id}/pay", response_model=BookingOut)
async def pay_booking(
    booking_id: int,
    data: PaymentRequest,
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> BookingOut:
    booking = await get_own_booking(session, booking_id, user)

    if booking.status == "paid":
        return booking_to_out(booking)
    if booking.status != "pending":
        raise HTTPException(status_code=409, detail="Эта бронь больше не активна")

    seat_ids = [seat.seat_id for seat in booking.seats]
    value = lock_value(booking.user_id, booking.id)

    if aware(booking.expires_at) < datetime.now(timezone.utc) or not await locks_held(
        booking.event_id, seat_ids, value
    ):
        booking.status = "expired"
        await session.commit()
        await release_seats(booking.event_id, seat_ids, value)
        await publisher.publish("booking.expired", domain_event("booking.expired", booking))
        raise HTTPException(status_code=410, detail="Время брони истекло. Выберите места заново")

    card_number = normalize_card(data.card_number)
    success, message = charge(card_number, data.expiry)
    if not success:
        session.add(
            Payment(booking_id=booking.id, amount=booking.total_amount, card_last4=card_number[-4:], status="declined")
        )
        await session.commit()
        raise HTTPException(status_code=402, detail=message)

    for seat in booking.seats:
        session.add(SoldSeat(event_id=booking.event_id, seat_id=seat.seat_id, booking_id=booking.id))
    session.add(
        Payment(booking_id=booking.id, amount=booking.total_amount, card_last4=card_number[-4:], status="succeeded")
    )
    booking.status = "paid"
    booking.paid_at = datetime.now(timezone.utc)
    booking.ticket_code = f"TL-{uuid.uuid4().hex[:12].upper()}"

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        await session.execute(update(Booking).where(Booking.id == booking_id).values(status="cancelled"))
        await session.commit()
        await release_seats(booking.event_id, seat_ids, value)
        raise HTTPException(status_code=409, detail="Места уже проданы. Оплата не выполнена") from None

    await release_seats(booking.event_id, seat_ids, value)
    await publisher.publish("booking.paid", domain_event("booking.paid", booking))
    return booking_to_out(booking)


@router.delete("/{booking_id}", response_model=BookingOut)
async def cancel_booking(
    booking_id: int,
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> BookingOut:
    booking = await get_own_booking(session, booking_id, user)
    if booking.status not in ("pending", "paid"):
        raise HTTPException(status_code=409, detail="Эту бронь нельзя отменить")

    was_paid = booking.status == "paid"
    if was_paid:
        if aware(booking.event_starts_at) < datetime.now(timezone.utc):
            raise HTTPException(status_code=400, detail="Мероприятие уже прошло, возврат невозможен")
        await session.execute(delete(SoldSeat).where(SoldSeat.booking_id == booking.id))
        await session.execute(
            update(Payment).where(Payment.booking_id == booking.id, Payment.status == "succeeded").values(status="refunded")
        )
    booking.status = "cancelled"
    await session.commit()

    await release_booking_locks(booking)
    await publisher.publish("booking.cancelled", domain_event("booking.cancelled", booking, refunded=was_paid))
    return booking_to_out(booking)


app.include_router(router)
