from typing import Any, Dict
from loguru import logger
from database.config import URL, KEY, HEADERS, TABLE_NAME
import database.core as core

async def create_user(vk_id: int, first_name: str = ""):
    if not URL or not KEY or not TABLE_NAME:
        core._log_user_storage_error("create_user", "configuration")
        return None
    if core.session is None or getattr(core.session, "closed", False) is True:
        core._log_user_storage_error("create_user", "session")
        return None
    # Остальные поля задаёт database_sync.sql. Не делаем upsert: он может
    # перезаписать баланс/прогресс уже существующего пользователя.
    payload = {"vk_id": vk_id, "first_name": first_name}
    headers = HEADERS.copy()
    headers["Prefer"] = "return=representation"
    status = None
    try:
        async with core.session.post(f"{URL}/rest/v1/{TABLE_NAME}", headers=headers, json=payload) as r:
            status = r.status
            if status in (200, 201):
                core._user_cache.pop(vk_id, None)
                try:
                    data = await r.json()
                except Exception:
                    core._log_user_storage_error("create_user", "invalid_response", status=status)
                    return None
                if not core._is_user_response(data, vk_id):
                    core._log_user_storage_error("create_user", "invalid_response", status=status)
                    return None
                core._local_cache_put(vk_id, data[0])
                logger.success("User storage create_user succeeded: status={}", status)
                return data[0]
            code = await core._postgrest_error_code(r)
            core._log_user_storage_error("create_user", "http", status=status, code=code)
        if status == 409 and code == "23505":
            # Строгое чтение обходит устаревший кеш. Только SELECT, без PATCH.
            return await core.get_user(vk_id, strict=True)
    except core.UserStorageError:
        # get_user уже безопасно залогировал причину отказа восстановления.
        return None
    except Exception:
        core._log_user_storage_error("create_user", "transport", status=status)
    return None


async def update_user(vk_id: int, updates: Dict[str, Any], invalidate_cache: bool = True):
    if not URL or not KEY or not TABLE_NAME:
        core._log_user_storage_error("update_user", "configuration")
        return None
    if core.session is None or getattr(core.session, "closed", False) is True:
        core._log_user_storage_error("update_user", "session")
        return None
    headers = HEADERS.copy()
    headers["Prefer"] = "return=representation"
    status = None
    try:
        async with core.session.patch(f"{URL}/rest/v1/{TABLE_NAME}?vk_id=eq.{vk_id}", headers=headers, json=updates) as r:
            status = r.status
            if status in (200, 204):
                if invalidate_cache:
                    core._user_cache.pop(vk_id, None)
                if status == 204:
                    if not invalidate_cache:
                        return core._local_cache_get(vk_id) or {"vk_id": vk_id, **updates}
                    try:
                        fresh_user = await core.get_user(vk_id, strict=True)
                    except core.UserStorageError:
                        return None
                    finally:
                        core._user_cache.pop(vk_id, None)
                    return fresh_user
                try:
                    data = await r.json()
                except Exception:
                    core._log_user_storage_error("update_user", "invalid_response", status=status)
                    return None
                if isinstance(data, list) and not data:
                    return None
                if core._is_user_response(data, vk_id):
                    return data[0]
                core._log_user_storage_error("update_user", "invalid_response", status=status)
            else:
                code = await core._postgrest_error_code(r)
                core._log_user_storage_error("update_user", "http", status=status, code=code)
    except Exception:
        core._log_user_storage_error("update_user", "transport", status=status)
    return None

async def delete_user(vk_id: int):
    if not URL or not KEY or core.session is None: return False
    try:
        async with core.session.delete(f"{URL}/rest/v1/{TABLE_NAME}?vk_id=eq.{vk_id}", headers=HEADERS) as r:
            return r.status in (200, 204)
    except Exception as e: logger.error(f"Ошибка в delete_user: {e}")
    return False

async def get_user_count():
    if not URL or not KEY or core.session is None: return 0
    headers = HEADERS.copy()
    headers["Prefer"] = "count=exact"
    try:
        async with core.session.get(f"{URL}/rest/v1/{TABLE_NAME}?select=vk_id&limit=1", headers=headers) as r:
            if r.status in (200, 206):
                content_range = r.headers.get("Content-Range", "")
                if "/" in content_range:
                    return int(content_range.split("/")[-1])
    except Exception as e: logger.error(f"Error in get_user_count: {e}")
    return 0

async def get_users_paginated(limit: int = 10, offset: int = 0):
    if not URL or not KEY or core.session is None: return []
    headers = HEADERS.copy()
    headers["Range"] = f"{offset}-{offset + limit - 1}"
    try:
        async with core.session.get(f"{URL}/rest/v1/{TABLE_NAME}?select=*&order=created_at.desc", headers=headers) as r:
            if r.status in (200, 206):
                return await r.json()
    except Exception as e: logger.error(f"Error in get_users_paginated: {e}")
    return []

async def add_energy(vk_id: int, energy: int):
    """Добавляет энергию пользователю (атомарно через RPC)"""
    from database.core import call_rpc
    result = await call_rpc("increment_user_balance", {"p_vk_id": vk_id, "p_amount": energy})
    if result:
        from cache import invalidate_user_cache
        await invalidate_user_cache(vk_id)
        logger.success(f"✅ Атомарно начислено {energy} энергии пользователю vk_id={vk_id}")
        return True
    return False


async def spend_user_balance(vk_id: int, amount: int) -> int | None:
    """Атомарное списание энергии через RPC: возвращает новый баланс или None, если энергии не хватает"""
    from database.core import call_rpc
    result = await call_rpc("spend_user_balance", {"p_vk_id": vk_id, "p_amount": amount})
    if isinstance(result, dict) and result.get("status") == "success":
        from cache import invalidate_user_cache
        await invalidate_user_cache(vk_id)
        try:
            return int(result.get("new_balance"))
        except (ValueError, TypeError):
            return None
    return None
