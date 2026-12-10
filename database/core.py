import asyncio
import re
import time

import aiohttp
from typing import Any, Optional
from loguru import logger
from database.config import URL, KEY, HEADERS, TABLE_NAME

session: Optional[aiohttp.ClientSession] = None
# Сильные ссылки на фоновые таски: create_task без ссылки может быть собран GC
# до завершения (аудит 2026-11-10)
_background_tasks: set = set()

async def init_db():
    global session
    if session is None:
        session = aiohttp.ClientSession(
            connector=aiohttp.TCPConnector(limit=100),
            # Таймаут по умолчанию у aiohttp ~5 минут: зависший вызов Supabase
            # блокирует обработчик, пока истекает Redis-лок (см. audit 2026-11)
            timeout=aiohttp.ClientTimeout(total=30),
        )

async def close_db():
    global session
    if session is not None:
        await session.close()
        session = None

# In-process кэш профиля (один воркер на Render): 0 сетевых вызовов на чтение.
# Раньше кэш жил в Upstash - каждый клик гонял 1-2 REST-вызова Redis
# (~100-200мс + квота команд), при лаге Upstash клики умирали.
_user_cache: dict[Any, tuple[float, dict]] = {}
_USER_CACHE_TTL = 30.0


def _local_cache_get(cache_key: Any) -> dict | None:
    entry = _user_cache.get(cache_key)
    if not entry:
        return None
    ts, user = entry
    if time.time() - ts > _USER_CACHE_TTL:
        _user_cache.pop(cache_key, None)
        return None
    if user.get("bonuses") is not None:
        return None  # незакоммиченная миграция bonuses - идём в БД
    return user


def _local_cache_put(cache_key: Any, user: dict):
    if len(_user_cache) > 5000:  # защита от роста памяти
        _user_cache.clear()
    _user_cache[cache_key] = (time.time(), user)


def _invalidate_user_caches(user: dict | None = None, *, vk_id: int | None = None, tg_id: int | None = None, account_id: str | None = None):
    """Инвалидирует все локальные ключи кеша для объединённого профиля."""
    target_vk = vk_id if vk_id is not None else (user.get("vk_id") if user else None)
    target_tg = tg_id if tg_id is not None else (user.get("tg_id") if user else None)
    target_acc = (
        str(account_id)
        if account_id is not None
        else (str(user["account_id"]) if user and user.get("account_id") is not None else None)
    )

    if user:
        if user.get("vk_id") is not None:
            _user_cache.pop(user["vk_id"], None)
        if user.get("tg_id") is not None:
            _user_cache.pop(("tg", user["tg_id"]), None)
        if user.get("account_id") is not None:
            _user_cache.pop(("acc", str(user["account_id"])), None)
    if vk_id is not None:
        _user_cache.pop(vk_id, None)
    if tg_id is not None:
        _user_cache.pop(("tg", tg_id), None)
    if account_id is not None:
        _user_cache.pop(("acc", str(account_id)), None)

    for key, (_ts, cached_user) in list(_user_cache.items()):
        if not isinstance(cached_user, dict):
            continue
        if (
            (target_acc is not None and cached_user.get("account_id") is not None and str(cached_user.get("account_id")) == target_acc)
            or (target_vk is not None and cached_user.get("vk_id") == target_vk)
            or (target_tg is not None and cached_user.get("tg_id") == target_tg)
        ):
            _user_cache.pop(key, None)


class UserStorageError(RuntimeError):
    """Ошибка чтения профиля, не содержащая тело ответа или данные пользователя."""

    def __init__(self, reason: str, *, status: int | None = None, code: str | None = None):
        self.reason = reason
        self.status = status
        self.code = code
        super().__init__(f"User storage error: {reason}; status={status}; code={code}")


async def _postgrest_error_code(response) -> str | None:
    """Из недоверенного тела ошибки извлекаем только SQLSTATE/PostgREST code."""
    try:
        data = await response.json()
    except Exception:
        return None
    code = data.get("code") if isinstance(data, dict) else None
    if isinstance(code, str) and re.fullmatch(r"(?:[0-9A-Z]{5}|PGRST[0-9]{3})", code):
        return code
    return None


def _log_user_storage_error(operation: str, reason: str, *, status=None, code=None):
    # Не логируем URL, vk_id, payload, тело ответа или текст исключений.
    logger.error("User storage {} failed: reason={} status={} code={}", operation, reason, status, code)


def _is_user_response(data, expected_value: int | str, field: str = "vk_id") -> bool:
    return (
        isinstance(data, list)
        and len(data) == 1
        and isinstance(data[0], dict)
        and str(data[0].get(field)) == str(expected_value)
    )


async def _get_user_by_field(
    field: str,
    value: int | str,
    *,
    cache_key: Any,
    strict: bool = False,
):
    """Универсальное чтение профиля из local cache или Supabase по заданному полю."""
    op_name = "get_user" if field == "vk_id" else f"get_user_by_{field}"

    def fail(reason, *, status=None, code=None):
        _log_user_storage_error(op_name, reason, status=status, code=code)
        if strict:
            raise UserStorageError(reason, status=status, code=code) from None
        return None

    if not URL or not KEY or not TABLE_NAME:
        return fail("configuration")
    if session is None or getattr(session, "closed", False) is True:
        return fail("session")

    if not strict:
        cached = _local_cache_get(cache_key)
        if cached is not None:
            return cached

    status = None
    try:
        async with session.get(f"{URL}/rest/v1/{TABLE_NAME}?{field}=eq.{value}", headers=HEADERS) as r:
            status = r.status
            if status != 200:
                code = await _postgrest_error_code(r)
                return fail("http", status=status, code=code)
            try:
                data = await r.json()
            except Exception:
                return fail("invalid_response", status=status)
            if isinstance(data, list) and not data:
                _user_cache.pop(cache_key, None)
                return None
            if not _is_user_response(data, value, field=field):
                return fail("invalid_response", status=status)
            user = data[0]
            # QA 2026-12: старые строки БД с явным NULL в purchased_sections
            # роняли профиль/настройки (.get(key, {}) от None не спасает).
            # Заменяем только явные None - отсутствующие ключи не трогаем,
            # их и так покрывают дефолты .get по коду.
            if "purchased_sections" in user and user["purchased_sections"] is None:
                user["purchased_sections"] = {}
            if "visit_streak" in user and user["visit_streak"] is None:
                user["visit_streak"] = 0
            if user.get("bonuses") is not None and user.get("vk_id") is not None:
                try:
                    new_balance = (user.get("balance", 0) * 10) + user["bonuses"]
                except (TypeError, ValueError):
                    return fail("invalid_response", status=status)
                user["balance"] = new_balance
                del user["bonuses"]
                from .users import update_user
                _task = asyncio.create_task(update_user(user["vk_id"], {"balance": new_balance, "bonuses": None}))
                _background_tasks.add(_task)
                _task.add_done_callback(_background_tasks.discard)
                return user
            _local_cache_put(cache_key, user)
            return user
    except UserStorageError:
        raise
    except Exception:
        return fail("transport", status=status)


async def get_user(vk_id: int, *, strict: bool = False):
    """Профиль по vk_id из local cache или Supabase; strict всегда проверяет БД."""
    return await _get_user_by_field("vk_id", vk_id, cache_key=vk_id, strict=strict)


async def get_user_by_tg(tg_id: int, *, strict: bool = False):
    """Профиль по tg_id из local cache или Supabase; strict всегда проверяет БД."""
    return await _get_user_by_field("tg_id", tg_id, cache_key=("tg", tg_id), strict=strict)


async def get_user_by_account_id(account_id: str, *, strict: bool = False):
    """Профиль по внутреннему account_id (UUID) из local cache или Supabase."""
    return await _get_user_by_field("account_id", str(account_id), cache_key=("acc", str(account_id)), strict=strict)

async def get_all_users():
    """Все пользователи с пагинацией: без Range-заголовка PostgREST молча
    обрезает ответ до 1000 строк (см. audit 2026-11)"""
    if not URL or not KEY or session is None: return []
    users = []
    page_size = 1000
    offset = 0
    try:
        while True:
            headers = HEADERS.copy()
            headers["Range"] = f"{offset}-{offset + page_size - 1}"
            async with session.get(f"{URL}/rest/v1/{TABLE_NAME}?select=*", headers=headers) as r:
                if r.status not in (200, 206):
                    logger.error(f"Supabase error in get_all_users: {r.status}")
                    break
                data = await r.json()
                if not data:
                    break
                users.extend(data)
                if len(data) < page_size:
                    break
                offset += page_size
    except Exception as e: logger.error(f"Ошибка в get_all_users: {e}")
    return users

async def get_user_by_cipher(cipher: str):
    """Поиск пользователя по теневому шифру"""
    if not URL or not KEY or session is None: return None
    try:
        # Используем параметры запроса для безопасной передачи данных (защита от инъекций в PostgREST)
        params = {
            "purchased_sections->>shadow_cipher": f"eq.{cipher.upper()}"
        }
        async with session.get(f"{URL}/rest/v1/{TABLE_NAME}", headers=HEADERS, params=params) as r:
            if r.status == 200:
                data = await r.json()
                if data: return data[0]
    except Exception as e: logger.error(f"Ошибка в get_user_by_cipher: {e}")
    return None

async def call_rpc(func_name: str, params: dict):
    """Вызов хранимой процедуры (RPC) в Supabase"""
    if not URL or not KEY or session is None: return None
    try:
        async with session.post(f"{URL}/rest/v1/rpc/{func_name}", headers=HEADERS, json=params) as r:
            if r.status in (200, 201, 204):
                # FIX (аудит 2026-11-10): 204 (void-RPC вроде increment_user_balance)
                # - это успех с пустым телом, а не ошибка парсинга; bare except
                # глотал и CancelledError
                if r.status == 204:
                    return True
                try:
                    return await r.json()
                except Exception:
                    return True
            else:
                text = await r.text()
                logger.error(f"Supabase RPC error {func_name}: {r.status} - {text}")
    except Exception as e:
        logger.error(f"Ошибка в call_rpc {func_name}: {e}")
    return None


def generate_promo_code(prefix: str = "TAROT", length: int = 4) -> str:
    """Генерирует читаемый промокод без похожих символов (0/O/1/I)."""
    import secrets

    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    suffix = "".join(secrets.choice(alphabet) for _ in range(length))
    clean_prefix = "".join(ch for ch in (prefix or "TAROT").upper() if ch.isalnum()) or "TAROT"
    return f"{clean_prefix}-{suffix}"


async def create_hidden_promo(code: str, energy_reward: int, max_uses: int = 10) -> dict | None:
    """Создаёт промокод в таблице hidden_promos (1 активация в руки, лимит max_uses)."""
    if not URL or not KEY or session is None:
        return None
    clean_code = (code or "").strip().upper()
    if not clean_code or energy_reward <= 0 or max_uses <= 0:
        return None
    payload = {
        "code": clean_code,
        "energy_reward": int(energy_reward),
        "max_uses": int(max_uses),
        "current_uses": 0,
    }
    headers = {**HEADERS, "Prefer": "return=representation"}
    try:
        async with session.post(f"{URL}/rest/v1/hidden_promos", headers=headers, json=payload) as r:
            if r.status in (200, 201):
                data = await r.json()
                if isinstance(data, list) and data:
                    return data[0]
                return payload
            text = await r.text()
            logger.error(f"Supabase create_hidden_promo error: {r.status} - {text}")
    except Exception as e:
        logger.error(f"Ошибка в create_hidden_promo: {e}")
    return None
