import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.consumer import run_consumer
from app.database import engine, get_session, init_db
from app.models import Notification
from app.schemas import NotificationOut, UnreadCountOut
from app.security import CurrentUser, require_user

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("notification-service")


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
    title="Notification Service",
    description="Воркер RabbitMQ и API уведомлений пользователя",
    version="1.0.0",
    docs_url="/api/notifications/docs",
    openapi_url="/api/notifications/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


@router.get("/health")
async def health() -> dict:
    return {"status": "ok", "service": "notification-service"}


@router.get("/unread-count", response_model=UnreadCountOut)
async def unread_count(
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> UnreadCountOut:
    count = await session.scalar(
        select(func.count(Notification.id)).where(Notification.user_id == user.id, Notification.is_read.is_(False))
    )
    return UnreadCountOut(unread=count or 0)


@router.post("/read-all", response_model=UnreadCountOut)
async def read_all(
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> UnreadCountOut:
    await session.execute(
        update(Notification)
        .where(Notification.user_id == user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    await session.commit()
    return UnreadCountOut(unread=0)


@router.get("/", response_model=list[NotificationOut])
async def list_notifications(
    unread_only: bool = False,
    limit: int = Query(50, ge=1, le=200),
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> list[Notification]:
    statement = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        statement = statement.where(Notification.is_read.is_(False))
    statement = statement.order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)
    return list((await session.execute(statement)).scalars().all())


@router.post("/{notification_id}/read", response_model=NotificationOut)
async def mark_read(
    notification_id: int,
    user: CurrentUser = Depends(require_user),
    session: AsyncSession = Depends(get_session),
) -> Notification:
    notification = await session.get(Notification, notification_id)
    if notification is None or notification.user_id != user.id:
        raise HTTPException(status_code=404, detail="Уведомление не найдено")
    notification.is_read = True
    await session.commit()
    return notification


app.include_router(router)
