"""Временная блокировка мест в Redis (TTL 10 минут по умолчанию)."""
from redis.asyncio import Redis

from app.config import REDIS_URL

redis_client: Redis = Redis.from_url(REDIS_URL, decode_responses=True)

# Атомарно: если хоть одно место занято — возвращает его порядковый номер, иначе ставит все блокировки.
ACQUIRE_SCRIPT = """
for i = 1, #KEYS do
  if redis.call('EXISTS', KEYS[i]) == 1 then
    return i
  end
end
for i = 1, #KEYS do
  redis.call('SET', KEYS[i], ARGV[1], 'EX', tonumber(ARGV[2]))
end
return 0
"""

# Удаляет блокировку только если она принадлежит данной брони.
RELEASE_SCRIPT = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""


def seat_key(event_id: int, seat_id: int) -> str:
    return f"seatlock:{event_id}:{seat_id}"


def lock_value(user_id: int, booking_id: int) -> str:
    return f"{user_id}:{booking_id}"


async def acquire_seats(event_id: int, seat_ids: list[int], value: str, ttl_seconds: int) -> int:
    """Возвращает 0 при успехе или seat_id первого занятого места."""
    keys = [seat_key(event_id, seat_id) for seat_id in seat_ids]
    conflict_index = await redis_client.eval(ACQUIRE_SCRIPT, len(keys), *keys, value, ttl_seconds)
    conflict_index = int(conflict_index)
    if conflict_index == 0:
        return 0
    return seat_ids[conflict_index - 1]


async def release_seats(event_id: int, seat_ids: list[int], value: str) -> None:
    for seat_id in seat_ids:
        await redis_client.eval(RELEASE_SCRIPT, 1, seat_key(event_id, seat_id), value)


async def locks_held(event_id: int, seat_ids: list[int], value: str) -> bool:
    for seat_id in seat_ids:
        if await redis_client.get(seat_key(event_id, seat_id)) != value:
            return False
    return True


async def locked_map(event_id: int) -> dict[int, str]:
    """seat_id -> значение блокировки («user_id:booking_id») для всех заблокированных мест."""
    result: dict[int, str] = {}
    async for key in redis_client.scan_iter(match=f"seatlock:{event_id}:*", count=500):
        value = await redis_client.get(key)
        if value is not None:
            result[int(key.rsplit(":", 1)[1])] = value
    return result
