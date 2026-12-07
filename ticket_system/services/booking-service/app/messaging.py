"""Публикация доменных событий в RabbitMQ (aio-pika)."""
import asyncio
import json
import logging

import aio_pika

from app.config import EXCHANGE_NAME, RABBITMQ_URL

logger = logging.getLogger("booking-service")


class EventPublisher:
    def __init__(self) -> None:
        self._connection: aio_pika.abc.AbstractRobustConnection | None = None
        self._channel: aio_pika.abc.AbstractChannel | None = None
        self._exchange: aio_pika.abc.AbstractExchange | None = None

    async def connect(self, retries: int = 30, delay: float = 2.0) -> None:
        last_error: Exception | None = None
        for attempt in range(1, retries + 1):
            try:
                self._connection = await aio_pika.connect_robust(RABBITMQ_URL)
                self._channel = await self._connection.channel()
                self._exchange = await self._channel.declare_exchange(
                    EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True
                )
                # Очереди потребителей объявляются и здесь, чтобы события не терялись до старта воркеров.
                notifications = await self._channel.declare_queue("notification.bookings", durable=True)
                await notifications.bind(self._exchange, routing_key="booking.*")
                recommendations = await self._channel.declare_queue("recommendation.bookings", durable=True)
                await recommendations.bind(self._exchange, routing_key="booking.paid")
                logger.info("Подключено к RabbitMQ (попытка %s)", attempt)
                return
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.warning("RabbitMQ недоступен (%s/%s): %s", attempt, retries, exc)
                await asyncio.sleep(delay)
        raise RuntimeError(f"Не удалось подключиться к RabbitMQ: {last_error}")

    async def publish(self, routing_key: str, payload: dict) -> bool:
        if self._exchange is None:
            logger.warning("RabbitMQ не подключён, событие %s не отправлено", routing_key)
            return False
        try:
            message = aio_pika.Message(
                body=json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8"),
                content_type="application/json",
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            )
            await self._exchange.publish(message, routing_key=routing_key)
            logger.info("Событие %s опубликовано (бронь %s)", routing_key, payload.get("booking_id"))
            return True
        except Exception:  # noqa: BLE001
            logger.exception("Не удалось отправить событие %s", routing_key)
            return False

    async def close(self) -> None:
        if self._connection is not None:
            await self._connection.close()
            self._connection = None


publisher = EventPublisher()
