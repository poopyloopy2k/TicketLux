"""Потребитель RabbitMQ: оплаченные бронирования превращаются в «покупки» для обучения рекомендаций."""
import asyncio
import json
import logging

import aio_pika

from app.config import EXCHANGE_NAME, RABBITMQ_URL
from app.database import SessionLocal
from app.engine import KIND_WEIGHTS
from app.models import Interaction

logger = logging.getLogger("recommendation-service")

QUEUE_NAME = "recommendation.bookings"
ROUTING_KEY = "booking.paid"


async def record_purchase(payload: dict) -> bool:
    user_id = payload.get("user_id")
    event_id = payload.get("event_id")
    if user_id is None or event_id is None:
        return False
    async with SessionLocal() as session:
        session.add(
            Interaction(user_id=int(user_id), event_id=int(event_id), kind="purchase", weight=KIND_WEIGHTS["purchase"])
        )
        await session.commit()
    logger.info("Покупка учтена в профиле: пользователь %s, мероприятие %s", user_id, event_id)
    return True


async def _on_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process(requeue=False, ignore_processed=True):
        try:
            await record_purchase(json.loads(message.body.decode("utf-8")))
        except Exception:  # noqa: BLE001
            logger.exception("Не удалось обработать сообщение")


async def run_consumer(retries: int = 60, delay: float = 2.0) -> None:
    connection = None
    for attempt in range(1, retries + 1):
        try:
            connection = await aio_pika.connect_robust(RABBITMQ_URL)
            break
        except Exception as exc:  # noqa: BLE001
            logger.warning("RabbitMQ недоступен (%s/%s): %s", attempt, retries, exc)
            await asyncio.sleep(delay)
    if connection is None:
        logger.error("Потребитель рекомендаций не запущен: RabbitMQ недоступен")
        return

    try:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        await queue.bind(exchange, routing_key=ROUTING_KEY)
        await queue.consume(_on_message)
        logger.info("Потребитель слушает очередь %s", QUEUE_NAME)
        await asyncio.Event().wait()
    finally:
        await connection.close()
