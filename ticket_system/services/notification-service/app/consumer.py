"""Воркер RabbitMQ: читает события бронирования и создаёт уведомления."""
import asyncio
import json
import logging

import aio_pika

from app.config import EXCHANGE_NAME, RABBITMQ_URL
from app.handlers import handle_payload

logger = logging.getLogger("notification-service")

QUEUE_NAME = "notification.bookings"
ROUTING_KEY = "booking.*"


async def _on_message(message: aio_pika.abc.AbstractIncomingMessage) -> None:
    async with message.process(requeue=False, ignore_processed=True):
        try:
            payload = json.loads(message.body.decode("utf-8"))
            await handle_payload(payload)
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
        logger.error("Воркер уведомлений не запущен: RabbitMQ недоступен")
        return

    try:
        channel = await connection.channel()
        await channel.set_qos(prefetch_count=10)
        exchange = await channel.declare_exchange(EXCHANGE_NAME, aio_pika.ExchangeType.TOPIC, durable=True)
        queue = await channel.declare_queue(QUEUE_NAME, durable=True)
        await queue.bind(exchange, routing_key=ROUTING_KEY)
        await queue.consume(_on_message)
        logger.info("Воркер уведомлений слушает очередь %s", QUEUE_NAME)
        await asyncio.Event().wait()
    finally:
        await connection.close()
