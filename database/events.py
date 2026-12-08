import datetime
from typing import Any, Dict, Optional
from loguru import logger
from database.config import URL, KEY, HEADERS
import database.core as core

async def add_event(user_id: int, action: str, metadata: Optional[Dict[str, Any]] = None, username: Optional[str] = None):
    if not URL or not KEY or core.session is None: return False
    payload = {
        "user_id": user_id,
        "username": username or "",
        "action": action,
        "metadata": metadata or {},
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }
    try:
        async with core.session.post(f"{URL}/rest/v1/events", headers=HEADERS, json=payload) as r:
            return r.status in (200, 201, 204)
    except Exception as e:
        logger.error(f"Error adding event {action} for {user_id}: {e}")
        return False

async def is_first_payment(user_id: int) -> bool:
    # FIX (аудит 2026-11-10): fail-open (True при сбое БД) дублировал событие
    # first_payment при каждом сбое - теперь fail-closed
    if not URL or not KEY or core.session is None: return False
    try:
        # Check for any existing payment events
        async with core.session.get(
            f"{URL}/rest/v1/events?user_id=eq.{user_id}&action=in.('energy_purchased','first_payment','vkpay_transaction')",
            headers=HEADERS
        ) as r:
            if r.status == 200:
                data = await r.json()
                return len(data) == 0
            logger.error(f"is_first_payment: Supabase вернул {r.status}")
            return False
    except Exception as e:
        logger.error(f"Error checking first payment for {user_id}: {e}")
    return False


def _total_from_content_range(content_range: Optional[str]) -> int:
    """Парсит общий размер выборки из Content-Range ("0-14/42" -> 42, "*/0" -> 0)."""
    if not content_range or "/" not in content_range:
        return 0
    try:
        return int(content_range.rsplit("/", 1)[-1])
    except ValueError:
        return 0


async def get_recent_events(
    limit: int = 15,
    offset: int = 0,
    user_id: Optional[int] = None,
    action_prefix: Optional[str] = None,
    hours: Optional[float] = None,
) -> tuple:
    """Журнал событий: (строки, общее число). Фильтры: user_id, префикс action, окно в часах."""
    if not URL or not KEY or core.session is None:
        return [], 0
    params: Dict[str, str] = {
        "limit": str(limit),
        "offset": str(offset),
        "order": "created_at.desc",
    }
    if hours is not None:
        since = (
            datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
        ).isoformat()
        params["created_at"] = f"gte.{since}"
    if user_id is not None:
        params["user_id"] = f"eq.{int(user_id)}"
    if action_prefix:
        params["action"] = f"like.{action_prefix}*"
    headers = HEADERS.copy()
    headers["Prefer"] = "count=exact"
    try:
        async with core.session.get(
            f"{URL}/rest/v1/events", headers=headers, params=params
        ) as r:
            if r.status not in (200, 206):
                logger.error(f"get_recent_events: Supabase вернул {r.status}")
                return [], 0
            data = await r.json()
            total = _total_from_content_range(r.headers.get("Content-Range"))
            return (data if isinstance(data, list) else []), total
    except Exception as e:
        logger.error(f"Ошибка get_recent_events: {e}")
        return [], 0


async def count_events_since(action_prefix: str, hours: float = 24.0) -> int:
    """Количество событий с данным префиксом action за последние N часов."""
    if not URL or not KEY or core.session is None:
        return 0
    since = (
        datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
    ).isoformat()
    headers = HEADERS.copy()
    headers["Prefer"] = "count=exact"
    params = {
        "select": "created_at",
        "created_at": f"gte.{since}",
        "action": f"like.{action_prefix}*",
        "limit": "1",
    }
    try:
        async with core.session.get(
            f"{URL}/rest/v1/events", headers=headers, params=params
        ) as r:
            if r.status not in (200, 206):
                return 0
            return _total_from_content_range(r.headers.get("Content-Range"))
    except Exception as e:
        logger.error(f"Ошибка count_events_since: {e}")
        return 0
