import logging

import httpx
from fastapi import HTTPException

from app.config import EVENT_SERVICE_URL

logger = logging.getLogger("booking-service")


async def _get_json(path: str) -> dict:
    url = f"{EVENT_SERVICE_URL}{path}"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
    except httpx.HTTPError as exc:
        logger.error("event-service недоступен: %s", exc)
        raise HTTPException(status_code=502, detail="Сервис мероприятий временно недоступен") from exc
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail="Ошибка сервиса мероприятий")
    return response.json()


async def fetch_event(event_id: int) -> dict:
    return await _get_json(f"/api/events/{event_id}")


async def fetch_seat_map(event_id: int) -> dict:
    return await _get_json(f"/api/events/{event_id}/seats")
