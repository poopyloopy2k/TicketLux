"""Преобразование доменных событий бронирования в уведомления пользователя."""
import logging
from datetime import datetime

from app.database import SessionLocal
from app.models import Notification

logger = logging.getLogger("notification-service")


def _format_date(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).strftime("%d.%m.%Y %H:%M")
    except ValueError:
        return value


def _seats_text(seats: list[dict]) -> str:
    return ", ".join(f"ряд {seat['row']} место {seat['number']}" for seat in seats)


def build_notification(payload: dict) -> dict | None:
    event_type = payload.get("event_type")
    title = payload.get("event_title", "мероприятие")
    seats = payload.get("seats", [])
    seats_text = _seats_text(seats)
    amount = payload.get("total_amount", 0)
    starts = _format_date(payload.get("event_starts_at"))

    if event_type == "booking.created":
        return {
            "kind": "booking_created",
            "title": "Места забронированы",
            "message": (
                f"Вы забронировали места на «{title}» ({seats_text}). "
                f"Сумма к оплате — {amount} ₽. Оплатите в течение 10 минут, иначе бронь будет снята."
            ),
        }
    if event_type == "booking.paid":
        return {
            "kind": "booking_paid",
            "title": "Билеты оплачены",
            "message": (
                f"Оплата {amount} ₽ прошла успешно. Билеты на «{title}» ({starts}): {seats_text}. "
                f"Код билета: {payload.get('ticket_code')}. QR-код доступен в личном кабинете."
            ),
        }
    if event_type == "booking.cancelled":
        refund = " Деньги будут возвращены на карту." if payload.get("refunded") else ""
        return {
            "kind": "booking_cancelled",
            "title": "Бронь отменена",
            "message": f"Бронь на «{title}» ({seats_text}) отменена.{refund}",
        }
    if event_type == "booking.expired":
        return {
            "kind": "booking_expired",
            "title": "Время брони истекло",
            "message": f"Вы не успели оплатить места на «{title}» — бронь снята, места снова доступны.",
        }
    return None


async def handle_payload(payload: dict) -> Notification | None:
    data = build_notification(payload)
    if data is None or "user_id" not in payload:
        logger.warning("Событие проигнорировано: %s", payload.get("event_type"))
        return None
    notification = Notification(
        user_id=int(payload["user_id"]),
        user_email=payload.get("user_email", ""),
        booking_id=payload.get("booking_id"),
        event_id=payload.get("event_id"),
        **data,
    )
    async with SessionLocal() as session:
        session.add(notification)
        await session.commit()
        await session.refresh(notification)
    # Имитация отправки email (в production здесь был бы SMTP / почтовый сервис)
    logger.info("[EMAIL] кому: %s | тема: %s", notification.user_email, notification.title)
    return notification
