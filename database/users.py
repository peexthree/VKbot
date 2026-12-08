import datetime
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


def _parse_iso_dt_utc(raw: Any) -> datetime.datetime | None:
    if not raw:
        return None
    try:
        if isinstance(raw, datetime.datetime):
            dt = raw
        else:
            dt = datetime.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt
    except Exception:
        return None


def _merge_purchased_sections(vk_sec: Any, tg_sec: Any) -> dict[str, Any]:
    merged: dict[str, Any] = dict(vk_sec) if isinstance(vk_sec, dict) else {}
    if not isinstance(tg_sec, dict):
        return merged
    for k, v in tg_sec.items():
        if k not in merged or merged[k] in (None, "", False, [], {}):
            merged[k] = v
        elif isinstance(merged[k], bool) or isinstance(v, bool):
            merged[k] = bool(merged[k] or v)
        elif isinstance(merged[k], list) and isinstance(v, list):
            combined = list(merged[k])
            for item in v:
                if item not in combined:
                    combined.append(item)
            merged[k] = combined
        elif isinstance(merged[k], dict) and isinstance(v, dict):
            merged[k] = {**v, **merged[k]}
    return merged


async def link_tg_to_vk_account(vk_id: int, tg_id: int, tg_username: str = "") -> dict[str, Any]:
    """Привязывает Telegram-аккаунт к существующему VK-профилю с безопасным неразрушающим слиянием."""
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

    if tg_user and tg_user.get("vk_id") is None:
        vk_balance = int(vk_user.get("balance") or 0)
        tg_balance = int(tg_user.get("balance") or 0)

        vk_skins = list(vk_user.get("purchased_skins") or ["olesya"])
        for skin in (tg_user.get("purchased_skins") or []):
            if skin not in vk_skins:
                vk_skins.append(skin)

        vk_cards = dict(tg_user.get("unlocked_cards") or {})
        vk_cards.update(vk_user.get("unlocked_cards") or {})

        merged_sections = _merge_purchased_sections(
            vk_user.get("purchased_sections"),
            tg_user.get("purchased_sections"),
        )

        vk_vip = _parse_iso_dt_utc(vk_user.get("vip_unlimited_expires_at"))
        tg_vip = _parse_iso_dt_utc(tg_user.get("vip_unlimited_expires_at"))
        best_vip = max([d for d in (vk_vip, tg_vip) if d is not None], default=None)

        vk_hist = list(vk_user.get("readings_history") or [])
        tg_hist = list(tg_user.get("readings_history") or [])
        seen_hist: set[str] = set()
        merged_hist: list[Any] = []
        for item in vk_hist + tg_hist:
            sig = repr(item)
            if sig not in seen_hist:
                seen_hist.add(sig)
                merged_hist.append(item)
            if len(merged_hist) >= 50:
                break

        destiny_data = vk_user.get("destiny_card_data")
        if not isinstance(destiny_data, dict) or not destiny_data:
            tg_destiny = tg_user.get("destiny_card_data")
            destiny_data = tg_destiny if isinstance(tg_destiny, dict) else {}

        merged_updates: Dict[str, Any] = {
            "balance": vk_balance + tg_balance,
            "purchased_skins": vk_skins,
            "used_skins_count": len(vk_skins),
            "unlocked_cards": vk_cards,
            "purchased_sections": merged_sections,
            "has_full_chart": bool(vk_user.get("has_full_chart") or tg_user.get("has_full_chart") or merged_sections.get("all")),
            "readings_history": merged_hist,
            "destiny_card_data": destiny_data,
            "visit_streak": max(int(vk_user.get("visit_streak") or 0), int(tg_user.get("visit_streak") or 0)),
            "active_referrals_count": max(
                int(vk_user.get("active_referrals_count") or 0),
                int(tg_user.get("active_referrals_count") or 0),
            ),
            "rituals_count": int(vk_user.get("rituals_count") or 0) + int(tg_user.get("rituals_count") or 0),
            "total_cards_received": int(vk_user.get("total_cards_received") or 0) + int(tg_user.get("total_cards_received") or 0),
            "dreams_analyzed_count": int(vk_user.get("dreams_analyzed_count") or 0) + int(tg_user.get("dreams_analyzed_count") or 0),
            "compatibility_partners_count": int(vk_user.get("compatibility_partners_count") or 0) + int(tg_user.get("compatibility_partners_count") or 0),
        }
        if best_vip is not None:
            merged_updates["vip_unlimited_expires_at"] = best_vip.isoformat()

        for field in ("birth_date", "birth_time", "birth_city", "core_profile", "email"):
            if not vk_user.get(field) and tg_user.get(field):
                merged_updates[field] = tg_user[field]

        if tg_user.get("is_registered") and not vk_user.get("is_registered"):
            merged_updates["is_registered"] = True

        # Шаг 1: сначала сохраняем слитые данные на VK-строку (без tg_id из-за UNIQUE constraint).
        staged = await update_user(vk_id, merged_updates)
        if not staged:
            return {"status": "update_failed"}

        # Шаг 2: удаляем отдельную TG-строку только после успешной записи на VK.
        deleted = await delete_tg_user(tg_id)
        if not deleted:
            await update_user(vk_id, {"balance": vk_balance})
            return {"status": "merge_delete_failed"}

    # Шаг 3: привязываем tg_id и tg_username к VK-строке.
    updated = await update_user(vk_id, {"tg_id": tg_id, "tg_username": tg_username or ""})
    if not updated:
        return {"status": "update_failed"}
    core._invalidate_user_caches(
        updated,
        vk_id=vk_id,
        tg_id=tg_id,
        account_id=str(updated.get("account_id") or vk_user.get("account_id") or "") or None,
    )
    return {"status": "linked", "user": updated}


async def get_new_tg_users_since(hours: float = 24.0, limit: int = 20) -> tuple:
    """Новые Telegram-пользователи за последние N часов: (строки, общее число)."""
    if not URL or not KEY or not TABLE_NAME or core.session is None:
        return [], 0
    since = (
        datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=hours)
    ).isoformat()
    params = {
        "tg_id": "not.is.null",
        "created_at": f"gte.{since}",
        "order": "created_at.desc",
        "limit": str(limit),
    }
    headers = HEADERS.copy()
    headers["Prefer"] = "count=exact"
    try:
        async with core.session.get(
            f"{URL}/rest/v1/{TABLE_NAME}", headers=headers, params=params
        ) as r:
            if r.status not in (200, 206):
                logger.error(f"get_new_tg_users_since: Supabase вернул {r.status}")
                return [], 0
            data = await r.json()
            total = 0
            cr = r.headers.get("Content-Range", "")
            if cr and "/" in cr:
                try:
                    total = int(cr.rsplit("/", 1)[-1])
                except ValueError:
                    total = len(data)
            return (data if isinstance(data, list) else []), total
    except Exception as e:
        logger.error(f"Ошибка get_new_tg_users_since: {e}")
        return [], 0
