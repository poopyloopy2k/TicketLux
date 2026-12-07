import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.catalog import catalog_cache
from app.consumer import run_consumer
from app.database import engine, get_session, init_db
from app.engine import (
    HALF_LIFE_DAYS,
    KIND_WEIGHTS,
    SCORE_WEIGHTS,
    describe_vectorizers,
    HistoryItem,
    Scored,
    personalized_events,
    popular_events,
    similar_events,
)
from app.models import Interaction
from app.schemas import InteractionIn, InteractionOut, ModelInfoOut, RecommendationOut
from app.security import CurrentUser, optional_user

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("recommendation-service")


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    worker = asyncio.create_task(run_consumer())
    yield
    worker.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await worker
    await engine.dispose()


app = FastAPI(
    title="Recommendation Service",
    description="Интеллектуальный подбор мероприятий: TF-IDF + косинусная близость + история пользователя",
    version="1.0.0",
    docs_url="/api/recommendations/docs",
    openapi_url="/api/recommendations/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


def to_out(items: list[Scored]) -> list[RecommendationOut]:
    return [
        RecommendationOut(event=item.event, score=round(item.score, 4), reason=item.reason, algorithm=item.algorithm)
        for item in items
    ]


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


async def load_history(session: AsyncSession, user_id: int) -> dict[int, HistoryItem]:
    rows = (
        await session.execute(
            select(Interaction)
            .where(Interaction.user_id == user_id)
            .order_by(Interaction.created_at.desc())
            .limit(500)
        )
    ).scalars().all()
    now = datetime.now(timezone.utc)
    history: dict[int, HistoryItem] = {}
    for row in rows:
        age_days = max(0.0, (now - _aware(row.created_at)).total_seconds() / 86400.0)
        decayed = row.weight * 0.5 ** (age_days / HALF_LIFE_DAYS)
        item = history.setdefault(row.event_id, HistoryItem(weight=0.0, purchased=False))
        item.weight += decayed
        item.purchased = item.purchased or row.kind == "purchase"
    return history


async def load_collaborative(session: AsyncSession, user_id: int, event_ids: list[int]) -> dict[int, float]:
    """Совстречаемость: какие ещё мероприятия выбирали пользователи с пересекающейся историей."""
    if not event_ids:
        return {}
    peers = (
        select(Interaction.user_id)
        .where(Interaction.event_id.in_(event_ids), Interaction.user_id != user_id)
        .distinct()
    )
    rows = (
        await session.execute(
            select(Interaction.event_id, func.sum(Interaction.weight))
            .where(Interaction.user_id.in_(peers), Interaction.event_id.not_in(event_ids))
            .group_by(Interaction.event_id)
        )
    ).all()
    return {event_id: float(total) for event_id, total in rows}


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "recommendation-service"}


@router.get("/model/info", response_model=ModelInfoOut)
async def model_info() -> ModelInfoOut:
    model = await catalog_cache.get()
    return ModelInfoOut(
        events_in_model=len(model.events),
        tfidf_features=model.n_features,
        vectorizer=describe_vectorizers(),
        weights={**SCORE_WEIGHTS, "half_life_days": HALF_LIFE_DAYS, **{f"kind_{k}": v for k, v in KIND_WEIGHTS.items()}},
    )


@router.post("/interactions", response_model=InteractionOut)
async def add_interaction(
    data: InteractionIn,
    user: CurrentUser | None = Depends(optional_user),
    session: AsyncSession = Depends(get_session),
) -> InteractionOut:
    if user is None:
        return InteractionOut(stored=False)
    # Защита от накрутки: повторный просмотр в течение 5 минут не учитываем
    recent = await session.scalar(
        select(func.count(Interaction.id)).where(
            Interaction.user_id == user.id,
            Interaction.event_id == data.event_id,
            Interaction.kind == data.kind,
            Interaction.created_at > datetime.now(timezone.utc) - timedelta(minutes=5),
        )
    )
    if recent:
        return InteractionOut(stored=False)
    session.add(
        Interaction(user_id=user.id, event_id=data.event_id, kind=data.kind, weight=KIND_WEIGHTS[data.kind])
    )
    await session.commit()
    return InteractionOut(stored=True)


@router.get("/similar/{event_id}", response_model=list[RecommendationOut])
async def similar(event_id: int, limit: int = Query(4, ge=1, le=20)) -> list[RecommendationOut]:
    model = await catalog_cache.get()
    if event_id not in model.index:
        raise HTTPException(status_code=404, detail="Мероприятие не найдено")
    return to_out(similar_events(model, event_id, limit))


@router.get("/", response_model=list[RecommendationOut])
async def recommend(
    limit: int = Query(8, ge=1, le=30),
    user: CurrentUser | None = Depends(optional_user),
    session: AsyncSession = Depends(get_session),
) -> list[RecommendationOut]:
    model = await catalog_cache.get()
    if user is None:
        return to_out(popular_events(model, limit))
    history = await load_history(session, user.id)
    collaborative = await load_collaborative(session, user.id, list(history.keys()))
    return to_out(personalized_events(model, history, collaborative, limit))


app.include_router(router)
