"""Загрузка каталога из event-service и кеширование обученной модели."""
import asyncio
import logging
import time

import httpx
from fastapi import HTTPException

from app.config import EVENT_SERVICE_URL
from app.engine import CatalogModel, build_model

logger = logging.getLogger("recommendation-service")

CACHE_TTL_SECONDS = 60


class CatalogCache:
    def __init__(self) -> None:
        self._model: CatalogModel | None = None
        self._built_at = 0.0
        self._lock = asyncio.Lock()

    async def get(self) -> CatalogModel:
        async with self._lock:
            if self._model is not None and time.monotonic() - self._built_at < CACHE_TTL_SECONDS:
                return self._model
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.get(f"{EVENT_SERVICE_URL}/api/events/", params={"limit": 200})
                    response.raise_for_status()
                events = response.json()
                if not events:
                    raise ValueError("каталог пуст")
                self._model = build_model(events)
                self._built_at = time.monotonic()
                logger.info("ML-модель обучена: %s мероприятий, %s признаков", len(events), self._model.n_features)
            except Exception as exc:  # noqa: BLE001
                logger.error("Не удалось обновить каталог: %s", exc)
                if self._model is None:
                    raise HTTPException(status_code=503, detail="Каталог мероприятий недоступен") from exc
            return self._model


catalog_cache = CatalogCache()
