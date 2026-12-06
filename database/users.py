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


async def create_tg_user(tg_id: int, first_name: str = "", tg_username: str = ""):
    """Создаёт нового пользователя, который впервые зашёл через Telegram."""
    if not URL or not KEY or not TABLE_NAME:
        core._log_user_storage_error("create_tg_user", "configuration")
        return None
    if core.session is None or getattr(core.session, "closed", False) is True:
        core._log_user_storage_error("create_tg_user", "session")
        return None
    payload = {
        "tg_id": tg_id,
        "first_name": first_name,
        "tg_username": tg_username or "",
        "primary_platform": "tg",
    }
    headers = HEADERS.copy()
    headers["Prefer"] = "return=representation"
    status = None
    code = None
    try:
        async with core.session.post(f"{URL}/rest/v1/{TABLE_NAME}", headers=headers, json=payload) as r:
            status = r.status
            if status in (200, 201):
                core._invalidate_user_caches(tg_id=tg_id)
                try:
                    data = await r.json()
                except Exception:
                    core._log_user_storage_error("create_tg_user", "invalid_response", status=status)
                    return None
                if not core._is_user_response(data, tg_id, field="tg_id"):
                    core._log_user_storage_error("create_tg_user", "invalid_response", status=status)
                    return None
                core._local_cache_put(("tg", tg_id), data[0])
                logger.success("User storage create_tg_user succeeded: status={}", status)
                return data[0]
            code = await core._postgrest_error_code(r)
            core._log_user_storage_error("create_tg_user", "http", status=status, code=code)
        if status == 409 and code == "23505":
            return await core.get_user_by_tg(tg_id, strict=True)
    except core.UserStorageError:
        return None
    except Exception:
        core._log_user_storage_error("create_tg_user", "transport", status=status)
    return None


async def _update_user_by_field(
    field: str,
    value: int | str,
    updates: Dict[str, Any],
    invalidate_cache: bool = True,
):
    op_name = "update_user" if field == "vk_id" else f"update_user_by_{field}"
    if not URL or not KEY or not TABLE_NAME:
        core._log_user_storage_error(op_name, "configuration")
        return None
    if core.session is None or getattr(core.session, "closed", False) is True:
        core._log_user_storage_error(op_name, "session")
        return None
    headers = HEADERS.copy()
    headers["Prefer"] = "return=representation"
    status = None
    cache_key = value if field == "vk_id" else (("tg", value) if field == "tg_id" else ("acc", str(value)))
    try:
        async with core.session.patch(f"{URL}/rest/v1/{TABLE_NAME}?{field}=eq.{value}", headers=headers, json=updates) as r:
            status = r.status
            if status in (200, 204):
                if invalidate_cache:
                    core._user_cache.pop(cache_key, None)
                if status == 204:
                    if not invalidate_cache:
                        return core._local_cache_get(cache_key) or {field: value, **updates}
                    try:
                        fresh_user = await core._get_user_by_field(field, value, cache_key=cache_key, strict=True)
                    except core.UserStorageError:
                        return None
                    finally:
                        core._invalidate_user_caches(
                            vk_id=value if field == "vk_id" else None,
                            tg_id=value if field == "tg_id" else None,
                            account_id=str(value) if field == "account_id" else None,
                        )
                    return fresh_user
                try:
                    data = await r.json()
                except Exception:
                    core._log_user_storage_error(op_name, "invalid_response", status=status)
                    return None
                if isinstance(data, list) and not data:
                    return None
                if core._is_user_response(data, value, field=field):
                    if invalidate_cache:
                        core._invalidate_user_caches(data[0])
                    return data[0]
                core._log_user_storage_error(op_name, "invalid_response", status=status)
            else:
                code = await core._postgrest_error_code(r)
                core._log_user_storage_error(op_name, "http", status=status, code=code)
    except Exception:
        core._log_user_storage_error(op_name, "transport", status=status)
    return None


async def update_user(vk_id: int, updates: Dict[str, Any], invalidate_cache: bool = True):
    return await _update_user_by_field("vk_id", vk_id, updates, invalidate_cache=invalidate_cache)


async def update_tg_user(tg_id: int, updates: Dict[str, Any], invalidate_cache: bool = True):
    return await _update_user_by_field("tg_id", tg_id, updates, invalidate_cache=invalidate_cache)


async def update_user_by_account_id(account_id: str, updates: Dict[str, Any], invalidate_cache: bool = True):
    return await _update_user_by_field("account_id", str(account_id), updates, invalidate_cache=invalidate_cache)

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


async def add_energy_by_account(account_id: str, energy: int) -> bool:
    """Атомарное начисление энергии по единому account_id (VK + TG)."""
    from database.core import call_rpc
    result = await call_rpc("increment_user_balance_by_account", {"p_account_id": str(account_id), "p_amount": energy})
    if result is not None and result is not False:
        core._invalidate_user_caches(account_id=str(account_id))
        logger.success(f"✅ Атомарно начислено {energy} энергии account_id={account_id}")
        return True
    return False


async def spend_user_balance_by_account(account_id: str, amount: int) -> int | None:
    """Атомарное списание энергии по единому account_id (VK + TG)."""
    from database.core import call_rpc
    result = await call_rpc("spend_user_balance_by_account", {"p_account_id": str(account_id), "p_amount": amount})
    if isinstance(result, list) and result:
        row = result[0]
        if isinstance(row, dict) and row.get("success"):
            core._invalidate_user_caches(account_id=str(account_id))
            try:
                return int(row.get("new_balance"))
            except (ValueError, TypeError):
                return None
    return None


async def delete_tg_user(tg_id: int) -> bool:
    """Удаляет отдельную TG-запись (используется при слиянии с VK-профилем)."""
    if not URL or not KEY or core.session is None:
        return False
    try:
        async with core.session.delete(f"{URL}/rest/v1/{TABLE_NAME}?tg_id=eq.{tg_id}&vk_id=is.null", headers=HEADERS) as r:
            if r.status in (200, 204):
                core._invalidate_user_caches(tg_id=tg_id)
                return True
    except Exception as e:
        logger.error(f"Ошибка в delete_tg_user: {e}")
    return False


async def link_tg_to_vk_account(vk_id: int, tg_id: int, tg_username: str = "") -> dict[str, Any]:
    """Привязывает Telegram-аккаунт к существующему VK-профилю с безопасным слиянием."""
    try:
        vk_user = await core.get_user(vk_id, strict=True)
        tg_user = await core.get_user_by_tg(tg_id, strict=True)
    except core.UserStorageError:
        return {"status": "storage_error"}

    if not vk_user:
        return {"status": "vk_not_found"}

    existing_tg = vk_user.get("tg_id")
    if existing_tg == tg_id:
        return {"status": "already_linked", "user": vk_user}
    if existing_tg is not None and existing_tg != tg_id:
        return {"status": "vk_already_linked_other"}

    if tg_user and tg_user.get("vk_id") not in (None, vk_id):
        return {"status": "tg_already_linked_other"}

    updates: Dict[str, Any] = {
        "tg_id": tg_id,
        "tg_username": tg_username or "",
    }

    if tg_user and tg_user.get("vk_id") is None:
        # Слияние баланса и прогресса из отдельного TG-профиля
        tg_balance = int(tg_user.get("balance") or 0)
        vk_balance = int(vk_user.get("balance") or 0)
        updates["balance"] = vk_balance + tg_balance

        vk_skins = list(vk_user.get("purchased_skins") or ["olesya"])
        for skin in (tg_user.get("purchased_skins") or []):
            if skin not in vk_skins:
                vk_skins.append(skin)
        updates["purchased_skins"] = vk_skins

        vk_cards = dict(vk_user.get("unlocked_cards") or {})
        for k, v in (tg_user.get("unlocked_cards") or {}).items():
            if k not in vk_cards:
                vk_cards[k] = v
        updates["unlocked_cards"] = vk_cards

        for field in ("birth_date", "birth_time", "birth_city", "core_profile", "email"):
            if not vk_user.get(field) and tg_user.get(field):
                updates[field] = tg_user[field]

        if tg_user.get("is_registered") and not vk_user.get("is_registered"):
            updates["is_registered"] = True

        deleted = await delete_tg_user(tg_id)
        if not deleted:
            return {"status": "merge_delete_failed"}

    updated = await update_user(vk_id, updates)
    if not updated:
        return {"status": "update_failed"}
    core._invalidate_user_caches(updated, vk_id=vk_id, tg_id=tg_id)
    return {"status": "linked", "user": updated}
