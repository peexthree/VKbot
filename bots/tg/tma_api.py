"""Authenticated aiohttp REST API for the Telegram Mini App (TMA)."""

import asyncio
import datetime
import hashlib
import hmac
import json
import os
import random
import re
import time
import urllib.parse
from typing import Any, Optional

from aiohttp import web
from loguru import logger

from ai.logic import generate_text
from ai.sections import extract_tags, generate_section
from bots.tg.handlers.skins_grimoire import (
    SKIN_UNLOCK_COST,
    _FREE_SKINS,
    _QUEST_SKINS,
    _activate_skin_updates,
    _get_skin_quest_progress,
    get_skin_category,
)
from bots.tg.pdf_helper import get_consts_module
from bots.tg.profile_utils import (
    calculate_rank,
    compute_daily_streak_update,
    get_lunar_phase_info,
    get_seasonal_line,
    redeem_promo_for_tg_user,
)
from bots.tg.reading_delivery import format_ai_reading
from cache import acquire_distributed_lock, release_distributed_lock
from cards_data import get_card_data, get_tarot_db
from configs.tarot_spreads import TAROT_SPREADS
from database import (
    UserStorageError,
    add_energy_by_account,
    create_tg_user,
    get_user_by_tg,
    spend_user_balance_by_account,
    update_tg_user,
)
from prompts.personas import SKIN_MAP

_INIT_DATA_MAX_AGE_SECONDS = 86400
_INIT_DATA_MAX_FUTURE_SKEW_SECONDS = 300


def _sanitize_tma_text(raw: Any, max_len: int = 300) -> str:
    text = str(raw or "").replace("\r", " ").replace("\n", " ")
    text = re.sub(r"[\x00-\x1f\x7f]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:max_len]


def _verify_tg_init_data(init_data: str, bot_token: str) -> dict | None:
    """Verify Telegram WebApp initData using official HMAC-SHA256 algorithm."""
    if not init_data or not bot_token:
        return None

    try:
        pairs = urllib.parse.parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
    except ValueError:
        return None

    parsed = dict(pairs)
    received_hash = parsed.pop("hash", None)
    auth_date_raw = parsed.get("auth_date")
    if not received_hash or not auth_date_raw:
        return None

    try:
        auth_date = int(auth_date_raw)
    except (TypeError, ValueError):
        return None

    now = time.time()
    if now - auth_date > _INIT_DATA_MAX_AGE_SECONDS or auth_date > now + _INIT_DATA_MAX_FUTURE_SKEW_SECONDS:
        return None

    data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    computed_hash = hmac.new(
        secret_key, data_check_string.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(computed_hash, received_hash):
        return None

    user_raw = parsed.get("user")
    if not user_raw:
        return None

    try:
        user_obj = json.loads(user_raw)
    except (TypeError, ValueError):
        return None

    if not isinstance(user_obj, dict) or "id" not in user_obj:
        return None

    return user_obj


def _cors_headers(request: web.Request) -> dict[str, str]:
    """Return CORS headers for allowed Telegram Mini App origins."""
    configured_origin = (
        os.getenv("TG_TMA_ORIGIN", "https://antitar.ru").strip()
        or "https://antitar.ru"
    )
    allowed_origins = {
        configured_origin,
        "https://antitar.ru",
        "https://www.antitar.ru",
        "https://antitar.vercel.app",
        "https://web.telegram.org",
    }
    origin = request.headers.get("Origin", "").strip()
    allow_origin = origin if origin in allowed_origins else configured_origin
    return {
        "Access-Control-Allow-Origin": allow_origin,
        "Access-Control-Allow-Headers": "Content-Type, X-Telegram-Init-Data",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Max-Age": "86400",
        "Vary": "Origin",
    }


def _json_response(
    request: web.Request, payload: dict[str, Any], status: int = 200
) -> web.Response:
    return web.json_response(payload, status=status, headers=_cors_headers(request))


def _json_error(
    request: web.Request, message: str, status: int = 400, **extra: Any
) -> web.Response:
    body: dict[str, Any] = {"ok": False, "error": message}
    body.update(extra)
    return _json_response(request, body, status=status)


def _get_bot_token(request: web.Request) -> str:
    token = os.getenv("TG_BOT_TOKEN", "").strip()
    if token:
        return token
    bot = request.app.get("tg_bot")
    return getattr(bot, "token", "") or ""


def _authenticate(request: web.Request) -> tuple[Optional[dict], Optional[web.Response]]:
    init_data = request.headers.get("X-Telegram-Init-Data", "").strip()
    bot_token = _get_bot_token(request)
    tg_user = _verify_tg_init_data(init_data, bot_token)
    if not tg_user:
        return None, _json_error(request, "Unauthorized", status=401)
    try:
        int(tg_user["id"])
    except (TypeError, ValueError):
        return None, _json_error(request, "Unauthorized", status=401)
    return tg_user, None


def _is_vip_active(user: dict) -> bool:
    raw = user.get("vip_unlimited_expires_at")
    if not raw:
        return False
    try:
        if isinstance(raw, datetime.datetime):
            expires_at = raw
        else:
            expires_at = datetime.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=datetime.timezone.utc)
        return expires_at > datetime.datetime.now(datetime.timezone.utc)
    except Exception:
        return False


def _owned_skins_list(user: dict) -> list[str]:
    purchased = list(user.get("purchased_skins") or [])
    active = str(user.get("active_skin") or "").strip()
    extra = [active] if active and active in SKIN_MAP else []
    return list(dict.fromkeys(purchased + extra + sorted(_FREE_SKINS)))


def _normalize_unlocked_cards(value) -> dict:
    """unlocked_cards всегда словарём {card_id_str: подпись}.

    Легаси-строки хранят список - dict(list) на нём падал в card_of_day/spread.
    Нормализуем в одном месте для всех читателей и писателей TMA."""
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, (list, tuple, set)):
        return {str(item): True for item in value if item not in (None, "")}
    return {}


# Знаменатели для квестов без скобок [curr/total] в тексте (honest_oracle - бары
# по двум тегам, saint_germain - бинарный VIP, cleopatra - профиль + скины)
_QUEST_TOTALS_WITHOUT_BRACKETS = {"honest_oracle": 2, "saint_germain": 1, "cleopatra": 4}


def _parse_quest_progress(quest_text: str, skin_key: str) -> tuple[Optional[int], Optional[int], Optional[int]]:
    """Структурированный прогресс квеста из текста _get_skin_quest_progress:
    [curr/total] скобками, иначе процент из прогресс-бара с известным знаменателем."""
    import re as _re

    text = quest_text or ""
    match = _re.search(r"\[(\d+)\s*/\s*(\d+)\]", text)
    if match:
        current, total = int(match.group(1)), int(match.group(2))
        if total > 0:
            return current, total, min(100, int(current / total * 100))
    percent_match = _re.search(r"(\d+)%", text)
    total = _QUEST_TOTALS_WITHOUT_BRACKETS.get(skin_key)
    if percent_match and total:
        percent = int(percent_match.group(1))
        return round(percent / 100 * total), total, percent
    return None, None, None


async def _save_generated_tags_bg(tg_id: int, reading_text: str) -> None:
    """Теги после генерации в TMA - как VK extract_and_save_tags: фоновой таской,
    слияние со свежими тегами из базы, кап 10. Без этого honest_oracle в чистом
    TMA никогда не рос: счётчики в Supabase пишутся только VK/TG-ботом."""
    try:
        new_tags = await extract_tags(reading_text or "")
        if not new_tags:
            return
        fresh = await get_user_by_tg(tg_id, strict=True)
        if not fresh:
            return
        old_tags = fresh.get("tags") or []
        if not isinstance(old_tags, list):
            old_tags = []
        merged = list(dict.fromkeys([*old_tags, *new_tags]))[-10:]
        if merged != old_tags:
            await update_tg_user(tg_id, {"tags": merged})
    except asyncio.CancelledError:
        return  # фоновая задача, отмена при shutdown штатная
    except Exception as e:
        logger.warning(f"TMA tag save failed for tg_id={tg_id}: {e}")


def _check_card_of_day_cooldown(user: dict) -> Optional[int]:
    """Return remaining hours if card_of_day is on 24h cooldown, else None."""
    purchased = user.get("purchased_sections") or {}
    last_used_str = purchased.get("card_of_day_last_used") if isinstance(purchased, dict) else None
    if not last_used_str:
        return None
    try:
        last_time = datetime.datetime.fromisoformat(str(last_used_str))
        if last_time.tzinfo is None:
            last_time = last_time.replace(tzinfo=datetime.timezone.utc)
        elapsed = (datetime.datetime.now(datetime.timezone.utc) - last_time).total_seconds()
        if elapsed < 24 * 3600:
            return max(1, int((24 * 3600 - elapsed) // 3600))
    except Exception:
        pass
    return None


def _build_personas_payload(user: Optional[dict] = None) -> list[dict[str, Any]]:
    consts = get_consts_module()
    names_map = getattr(consts, "SKIN_DISPLAY_NAMES", {})
    descs_map = getattr(consts, "CHARACTER_DESCRIPTIONS", {})
    visuals_map = getattr(consts, "SKIN_VISUALS", {})
    phrases_map = getattr(consts, "SKIN_STATUS_PHRASES", {})

    owned_set = set(_owned_skins_list(user)) if user else set(_FREE_SKINS)
    active_skin = str((user or {}).get("active_skin") or "olesya")

    personas: list[dict[str, Any]] = []
    for key in SKIN_MAP:
        raw_desc = descs_map.get(key, "")
        concept = ""
        style = ""
        effect = ""
        if isinstance(raw_desc, dict):
            concept = str(raw_desc.get("concept") or "")
            style = str(raw_desc.get("style") or "")
            effect = str(raw_desc.get("effect") or "")
            parts = [concept, style, effect]
            desc_text = "\n\n".join(p for p in parts if p)
        else:
            desc_text = str(raw_desc or "")

        category = get_skin_category(key)
        can_buy = category == "premium"
        is_owned = key in owned_set
        quest_completed = False
        quest_text = ""
        quest_current = quest_total = quest_percent = None
        if category == "quest":
            quest_completed, quest_text = _get_skin_quest_progress(user or {}, key)
            quest_current, quest_total, quest_percent = _parse_quest_progress(quest_text, key)

        # Явное следующее действие для фронта (раньше выводилось из тройки полей):
        # active сейчас, activate свой, claim награда, buy за энергию, locked квест
        balance_now = int((user or {}).get("balance") or 0)
        if active_skin == key and is_owned:
            action = "active"
        elif is_owned:
            action = "activate"
        elif category == "quest" and quest_completed:
            action = "claim"
        elif can_buy:
            action = "buy"
        else:
            action = "locked"

        if category == "free":
            unlock_hint = "Базовый проводник — открыт с самого начала пути"
        elif category == "premium":
            unlock_hint = f"Открывается за {SKIN_UNLOCK_COST} ⚡ энергии"
        else:
            unlock_hint = quest_text.split("\n")[0] if quest_text else "Открывается за выполнение достижения"

        personas.append(
            {
                "key": key,
                "name": names_map.get(key, key),
                "description": desc_text,
                "concept": concept,
                "style": style,
                "effect": effect,
                "quote": phrases_map.get(key, ""),
                "visual": visuals_map.get(key, ""),
                "category": category,
                "is_free": category == "free",
                "can_buy": can_buy,
                "cost": SKIN_UNLOCK_COST if can_buy else 0,
                "is_owned": is_owned,
                "is_active": active_skin == key,
                "quest_completed": bool(quest_completed),
                "quest_text": quest_text,
                "quest_current": quest_current,
                "quest_total": quest_total,
                "quest_percent": quest_percent,
                "action": action,
                "can_afford": bool(can_buy and balance_now >= SKIN_UNLOCK_COST),
                "unlock_hint": unlock_hint,
            }
        )
    return personas


async def handle_tma_options(request: web.Request) -> web.Response:
    """Handle CORS preflight requests for /tg/api/*."""
    return web.Response(status=204, headers=_cors_headers(request))


async def _load_active_tma_user(
    request: web.Request,
    tg_user: dict,
    *,
    create_if_missing: bool = False,
) -> tuple[Optional[dict], Optional[web.Response]]:
    """Загружает профиль TG с проверкой UserStorageError (503+CORS) и admin_blocked (403)."""
    tg_id = int(tg_user["id"])
    try:
        user = await get_user_by_tg(tg_id, strict=True)
    except UserStorageError:
        return None, _json_error(request, "Сервис временно перегружен, попробуй через минуту", status=503)

    if not user and create_if_missing:
        user = await create_tg_user(
            tg_id,
            first_name=str(tg_user.get("first_name") or ""),
            tg_username=str(tg_user.get("username") or ""),
        )
        if user:
            bot = request.app.get("tg_bot")
            if bot:
                from bots.tg.monitoring import notify_new_user

                await notify_new_user(
                    bot,
                    tg_id,
                    first_name=str(tg_user.get("first_name") or ""),
                    tg_username=str(tg_user.get("username") or ""),
                    source="tma",
                )
        if not user:
            return None, _json_error(request, "Не удалось загрузить профиль", status=500)

    if not user:
        return None, _json_error(request, "Профиль не найден", status=404)

    sections = user.get("purchased_sections")
    if isinstance(sections, dict) and sections.get("admin_blocked"):
        return None, _json_error(request, "Аккаунт временно заморожен", status=403)

    return user, None


async def handle_tma_me(request: web.Request) -> web.Response:
    """GET /tg/api/me — return TG user profile, lunar/seasonal context, spreads, and personas."""
    tg_user, err = _authenticate(request)
    if err is not None or tg_user is None:
        return err  # type: ignore[return-value]

    tg_id = int(tg_user["id"])
    user, user_err = await _load_active_tma_user(request, tg_user, create_if_missing=True)
    if user_err is not None or user is None:
        return user_err  # type: ignore[return-value]

    level, rank = calculate_rank(user)
    purchased_sections = user.get("purchased_sections") or {}
    has_full_chart = bool(
        user.get("has_full_chart")
        or (isinstance(purchased_sections, dict) and purchased_sections.get("all"))
    )
    lunar_name, lunar_hint = get_lunar_phase_info()
    today_str = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    rem_h = _check_card_of_day_cooldown(user)
    daily_card_cached = (
        purchased_sections.get("daily_card_cache")
        if rem_h is not None and isinstance(purchased_sections, dict)
        else None
    )

    profile = {
        "tg_id": tg_id,
        "first_name": user.get("first_name") or tg_user.get("first_name") or "Путник",
        "balance": int(user.get("balance") or 0),
        "level": level,
        "rank": rank,
        "visit_streak": int(user.get("visit_streak") or 0),
        "active_skin": user.get("active_skin") or "olesya",
        "purchased_skins": _owned_skins_list(user),
        "unlocked_cards": _normalize_unlocked_cards(user.get("unlocked_cards")),
        "collection": {
            "collected": len(_normalize_unlocked_cards(user.get("unlocked_cards"))),
            "total": 78,
            "major_collected": sum(
                1 for cid in _normalize_unlocked_cards(user.get("unlocked_cards"))
                if str(cid).isdigit() and int(cid) < 22
            ),
            "major_total": 22,
        },
        "readings_history": user.get("readings_history") or [],
        "destiny_card_data": user.get("destiny_card_data") or {},
        "daily_bonus_claimed": str(user.get("last_daily_bonus_date") or "") == today_str,
        "daily_card": daily_card_cached,
        "card_of_day_remaining_hours": rem_h,
        "is_vip": _is_vip_active(user),
        "has_full_chart": has_full_chart,
        "vk_linked": bool(user.get("vk_id")),
    }

    spreads_list = [
        {
            "id": k,
            "key": k,
            "title": sp.get("title", k),
            "description": sp.get("desc", ""),
            "cards_count": int(sp.get("cards_count") or 3),
            "cost": int(sp.get("cost") or 0),
            "positions": sp.get("positions") or [],
            "menu_title": sp.get("menu_title", ""),
            "badge": sp.get("badge", ""),
            "image_name": sp.get("image_name", ""),
            "has_pdf": bool(sp.get("has_pdf")),
        }
        for k, sp in TAROT_SPREADS.items()
    ]

    return _json_response(
        request,
        {
            "ok": True,
            "profile": profile,
            "lunar": {"name": lunar_name, "hint": lunar_hint},
            "seasonal": get_seasonal_line(),
            "spreads": spreads_list,
            "personas": _build_personas_payload(user),
        },
    )


async def handle_tma_skin(request: web.Request) -> web.Response:
    """POST /tg/api/skin — switch to an owned skin or buy and activate a new one."""
    tg_user, err = _authenticate(request)
    if err is not None or tg_user is None:
        return err  # type: ignore[return-value]

    try:
        body = await request.json()
    except Exception:
        return _json_error(request, "Некорректный JSON", status=400)

    skin_key = str((body or {}).get("skin") or (body or {}).get("skin_id") or "").strip()
    if skin_key not in SKIN_MAP:
        return _json_error(request, "Неизвестный проводник", status=400)

    tg_id = int(tg_user["id"])
    user, user_err = await _load_active_tma_user(request, tg_user)
    if user_err is not None or user is None:
        return user_err  # type: ignore[return-value]
    if not user.get("account_id"):
        return _json_error(request, "Профиль не найден", status=404)

    owned_set = set(_owned_skins_list(user))
    if skin_key in owned_set:
        updated = await update_tg_user(tg_id, _activate_skin_updates(user, skin_key))
        final_user = updated or user
        return _json_response(
            request,
            {
                "ok": True,
                "active_skin": skin_key,
                "purchased_skins": _owned_skins_list(final_user),
                "balance": int(final_user.get("balance") or 0),
            },
        )

    account_id = str(user["account_id"])
    category = get_skin_category(skin_key)
    lock_key = f"skin_claim:{account_id}" if category == "quest" else f"skin_buy:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        return _json_error(request, "Подожди секунду…", status=429)

    try:
        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        fresh_purchased = list(fresh_user.get("purchased_skins") or [])
        if skin_key in set(_owned_skins_list(fresh_user)):
            updated = await update_tg_user(tg_id, _activate_skin_updates(fresh_user, skin_key))
            final_user = updated or fresh_user
            return _json_response(
                request,
                {
                    "ok": True,
                    "active_skin": skin_key,
                    "purchased_skins": _owned_skins_list(final_user),
                    "balance": int(final_user.get("balance") or 0),
                },
            )

        if category == "quest":
            quest_completed, _ = _get_skin_quest_progress(fresh_user, skin_key)
            if not quest_completed:
                return _json_error(
                    request,
                    "Этого проводника нельзя купить — он открывается только за выполнение достижения",
                    status=403,
                )
            if skin_key not in fresh_purchased:
                fresh_purchased.append(skin_key)
            updated = await update_tg_user(
                tg_id,
                _activate_skin_updates(fresh_user, skin_key, {"purchased_skins": fresh_purchased}),
            )
            if not updated:
                return _json_error(request, "Ошибка сохранения награды", status=500)
            return _json_response(
                request,
                {
                    "ok": True,
                    "claimed": True,
                    "active_skin": skin_key,
                    "purchased_skins": _owned_skins_list(updated),
                    "balance": int(updated.get("balance") or fresh_user.get("balance") or 0),
                },
            )

        new_balance = await spend_user_balance_by_account(account_id, SKIN_UNLOCK_COST)
        if new_balance is None:
            return _json_error(request, "Недостаточно энергии", status=402)

        fresh_purchased.append(skin_key)
        updated = await update_tg_user(
            tg_id,
            _activate_skin_updates(fresh_user, skin_key, {"purchased_skins": fresh_purchased}),
        )
        if not updated:
            await add_energy_by_account(account_id, SKIN_UNLOCK_COST)
            return _json_error(request, "Ошибка сохранения, энергия возвращена", status=500)

        return _json_response(
            request,
            {
                "ok": True,
                "purchased": True,
                "active_skin": skin_key,
                "purchased_skins": _owned_skins_list(updated),
                "balance": int(new_balance),
            },
        )
    finally:
        await release_distributed_lock(lock_key)


async def handle_tma_daily_bonus(request: web.Request) -> web.Response:
    """POST /tg/api/daily_bonus — claim daily energy bonus once per UTC day."""
    tg_user, err = _authenticate(request)
    if err is not None or tg_user is None:
        return err  # type: ignore[return-value]

    tg_id = int(tg_user["id"])
    user, user_err = await _load_active_tma_user(request, tg_user)
    if user_err is not None or user is None:
        return user_err  # type: ignore[return-value]
    if not user.get("account_id"):
        return _json_error(request, "Профиль не найден", status=404)

    today_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    if user.get("last_daily_bonus_date") == today_utc:
        return _json_error(request, "Ежедневный бонус уже получен сегодня", status=409)

    account_id = str(user["account_id"])
    lock_key = f"daily:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        return _json_error(request, "Бонус уже начисляется, подожди секунду", status=429)

    try:
        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        if fresh_user.get("last_daily_bonus_date") == today_utc:
            return _json_error(request, "Ежедневный бонус уже получен сегодня", status=409)

        new_streak, today_str, streak_changed = compute_daily_streak_update(fresh_user)
        streak_for_bonus = max(int(fresh_user.get("visit_streak") or 0), new_streak - 1 if streak_changed else new_streak)
        bonus = 50 + min(streak_for_bonus, 7) * 10

        user_updates: dict[str, Any] = {"last_daily_bonus_date": today_utc}
        if streak_changed:
            user_updates["last_active_date"] = today_str
            user_updates["visit_streak"] = new_streak

        updated = await update_tg_user(tg_id, user_updates)
        if not updated:
            return _json_error(request, "Не удалось сохранить бонус", status=500)

        added = await add_energy_by_account(account_id, bonus)
        if not added:
            await update_tg_user(tg_id, {"last_daily_bonus_date": fresh_user.get("last_daily_bonus_date") or ""})
            return _json_error(request, "Не удалось начислить бонус", status=500)

        fresh_after = await get_user_by_tg(tg_id, strict=True)
        new_balance = int(
            (fresh_after or updated or {}).get("balance")
            or (int(fresh_user.get("balance") or 0) + bonus)
        )
        return _json_response(
            request,
            {
                "ok": True,
                "bonus": bonus,
                "balance": new_balance,
                "visit_streak": new_streak,
            },
        )
    finally:
        await release_distributed_lock(lock_key)


async def handle_tma_card_of_day(request: web.Request) -> web.Response:
    """POST /tg/api/card_of_day — draw daily card with 24h cooldown and +100 energy."""
    tg_user, err = _authenticate(request)
    if err is not None or tg_user is None:
        return err  # type: ignore[return-value]

    tg_id = int(tg_user["id"])
    user, user_err = await _load_active_tma_user(request, tg_user)
    if user_err is not None or user is None:
        return user_err  # type: ignore[return-value]
    if not user.get("account_id"):
        return _json_error(request, "Профиль не найден", status=404)

    account_id = str(user["account_id"])
    lock_key = f"card_of_day:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=60):
        return _json_error(request, "Карта уже открывается, подожди пару секунд", status=429)

    try:
        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        rem_h = _check_card_of_day_cooldown(fresh_user)
        if rem_h is not None:
            return _json_error(
                request,
                f"Сегодняшняя карта уже открыта. Возвращайся через {rem_h} ч.",
                status=429,
                remaining_hours=rem_h,
            )

        db = get_tarot_db()
        if not db:
            return _json_error(request, "Колода временно недоступна", status=503)

        card_id = str(random.choice(list(db.keys())))
        card_data = get_card_data(card_id)
        card_name = card_data.get("name") or f"Аркан #{card_id}"

        raw_reading = await generate_section(
            section="card_of_day",
            date=fresh_user.get("birth_date") or "01.01.1995",
            time=fresh_user.get("birth_time") or "12:00",
            city=fresh_user.get("birth_city") or "",
            core_profile=fresh_user.get("core_profile") or "",
            first_name=fresh_user.get("first_name") or "",
            skin=fresh_user.get("active_skin") or "olesya",
            card_id=card_id,
            card_data=card_data,
            tags=fresh_user.get("tags") or [],
            return_json=True,
            purchased_skins=fresh_user.get("purchased_skins") or ["olesya"],
        )
        reading = format_ai_reading(raw_reading)
        if not reading:
            return _json_error(
                request, "Звезды сегодня туманны, попробуй через минуту", status=502
            )

        purchased = dict(fresh_user.get("purchased_sections") or {})
        purchased["card_of_day_last_used"] = datetime.datetime.now(
            datetime.timezone.utc
        ).isoformat()
        daily_card_payload = {
            "id": card_id,
            "card_id": card_id,
            "name": card_name,
            "reading": reading[:2000],
        }
        purchased["daily_card_cache"] = daily_card_payload
        unlocked = _normalize_unlocked_cards(fresh_user.get("unlocked_cards"))
        # Подпись первого касания не затираем (как VK): повторная карта дня
        # не должна стирать контекст первого открытия на связанном аккаунте
        is_new_card = card_id not in unlocked
        unlocked.setdefault(card_id, card_name)

        new_streak, today_str, streak_changed = compute_daily_streak_update(fresh_user)
        user_updates: dict[str, Any] = {
            "purchased_sections": purchased,
            "unlocked_cards": unlocked,
            "rituals_count": int(fresh_user.get("rituals_count") or 0) + 1,
            "total_cards_received": int(fresh_user.get("total_cards_received") or 0) + 1,
        }
        if streak_changed:
            user_updates["last_active_date"] = today_str
            user_updates["visit_streak"] = new_streak

        updated = await update_tg_user(tg_id, user_updates)
        if not updated:
            return _json_error(request, "Не удалось сохранить карту дня", status=500)

        asyncio.create_task(_save_generated_tags_bg(tg_id, reading))
        await add_energy_by_account(account_id, 100)
        fresh_after = await get_user_by_tg(tg_id, strict=True)
        new_balance = int(
            (fresh_after or updated or {}).get("balance")
            or (int(fresh_user.get("balance") or 0) + 100)
        )
        return _json_response(
            request,
            {
                "ok": True,
                "card_id": card_id,
                "card_name": card_name,
                "reading": reading,
                "daily_card": daily_card_payload,
                "visit_streak": new_streak,
                "balance": new_balance,
                "newly_unlocked": [card_id] if is_new_card else [],
            },
        )
    except Exception as e:
        logger.error(f"Ошибка TMA card_of_day (tg_id={tg_id}): {e}")
        return _json_error(
            request, "Звезды сегодня туманны, попробуй через минуту", status=500
        )
    finally:
        await release_distributed_lock(lock_key)


async def handle_tma_spread(request: web.Request) -> web.Response:
    """POST /tg/api/spread — perform a paid tarot spread with auto-refund on AI failure."""
    tg_user, err = _authenticate(request)
    if err is not None or tg_user is None:
        return err  # type: ignore[return-value]

    try:
        body = await request.json()
    except Exception:
        return _json_error(request, "Некорректный JSON", status=400)

    spread_key = str((body or {}).get("spread_key") or (body or {}).get("spread_id") or "").strip()
    spread = TAROT_SPREADS.get(spread_key)
    if not spread:
        return _json_error(request, "Расклад не найден", status=400)

    raw_selected = (body or {}).get("selected_cards") or (body or {}).get("card_ids") or []
    if not isinstance(raw_selected, list):
        return _json_error(request, "selected_cards должен быть списком", status=400)

    tg_id = int(tg_user["id"])
    user, user_err = await _load_active_tma_user(request, tg_user)
    if user_err is not None or user is None:
        return user_err  # type: ignore[return-value]
    if not user.get("account_id"):
        return _json_error(request, "Профиль не найден", status=404)

    account_id = str(user["account_id"])
    lock_key = f"spread:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=45):
        return _json_error(request, "Расклад уже выполняется, подожди секунду", status=429)

    try:
        db = get_tarot_db()
        if not db:
            return _json_error(request, "Колода временно недоступна", status=503)

        cards_count = int(spread.get("cards_count") or 3)
        valid_keys = {str(k) for k in db.keys()}
        drawn_cards: list[str] = []
        for item in raw_selected:
            cid = str(item)
            if cid in valid_keys and cid not in drawn_cards:
                drawn_cards.append(cid)
            if len(drawn_cards) >= cards_count:
                break

        if len(drawn_cards) < cards_count:
            remaining = [k for k in valid_keys if k not in drawn_cards]
            need = min(cards_count - len(drawn_cards), len(remaining))
            if need > 0:
                drawn_cards.extend(random.sample(remaining, need))

        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        cost = int(spread.get("cost") or 0)
        new_balance: Optional[int]
        if cost > 0:
            new_balance = await spend_user_balance_by_account(account_id, cost)
            if new_balance is None:
                return _json_error(request, "Недостаточно энергии", status=402)
        else:
            new_balance = int(fresh_user.get("balance") or 0)

        positions = spread.get("positions") or []
        cards_out: list[dict[str, str]] = []
        cards_block_lines: list[str] = []
        card_names: list[str] = []

        for idx, cid in enumerate(drawn_cards):
            cdata = get_card_data(cid)
            cname = cdata.get("name") or f"Аркан #{cid}"
            pos_label = positions[idx] if idx < len(positions) else f"Позиция {idx + 1}"
            card_names.append(cname)
            cards_out.append({"id": cid, "name": cname, "position": pos_label})
            cards_block_lines.append(f"{idx + 1}. {pos_label} — Карта: {cname}")

        skin = fresh_user.get("active_skin") or "olesya"
        name = _sanitize_tma_text(fresh_user.get("first_name") or "Путник", max_len=64)
        birth = _sanitize_tma_text(fresh_user.get("birth_date") or "не указана", max_len=32)
        clean_question = _sanitize_tma_text((body or {}).get("question") or "", max_len=300)
        question_block = f"Запрос / ситуация пользователя: «{clean_question}»\n" if clean_question else ""

        prompt = (
            f"Ты проводишь сакральный расклад Таро «{spread['title']}» для пользователя {name} "
            f"(дата рождения: {birth}).\n"
            f"{question_block}"
            f"Выпавшие карты по позициям:\n" + "\n".join(cards_block_lines) + "\n\n"
            f"Сделай глубокий, точный и поддерживающий разбор каждой позиции и общий вывод-совет. "
            f"Пиши живым русским языком, без markdown-решёток и лишней воды (до 2500 символов)."
        )

        try:
            reading = await generate_text(prompt=prompt, skin=skin)
            if not reading or not isinstance(reading, str):
                raise RuntimeError("AI returned empty response")
        except Exception as e:
            logger.error(f"Ошибка генерации TMA расклада ({spread_key}, tg_id={tg_id}): {e}")
            if cost > 0:
                await add_energy_by_account(account_id, cost)
            return _json_error(
                request,
                "Звезды сегодня туманны, попробуй через минуту (энергия возвращена)",
                status=502,
            )

        unlocked = _normalize_unlocked_cards(fresh_user.get("unlocked_cards"))
        newly_unlocked = [cid for cid in drawn_cards if cid not in unlocked]
        for idx, cid in enumerate(drawn_cards):
            # Первое касание не затираем (паритет с VK на связанном аккаунте)
            unlocked.setdefault(cid, card_names[idx])

        history = list(fresh_user.get("readings_history") or [])
        history.append(
            {
                "section": spread_key,
                "title": spread["title"],
                "card_ids": [int(c) if str(c).isdigit() else str(c) for c in drawn_cards],
                "cards": card_names,
                "summary": reading.strip()[:3500],
                "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            }
        )
        # История нужна VK-логике достижений целиком (ai_mom по длине, anubis
        # по составу разделов) - обрезка до 10 ломала её на связанном аккаунте
        history = history[-50:]

        updated = await update_tg_user(
            tg_id,
            {
                "unlocked_cards": unlocked,
                "rituals_count": int(fresh_user.get("rituals_count") or 0) + 1,
                "total_cards_received": int(fresh_user.get("total_cards_received") or 0)
                + len(drawn_cards),
                "readings_history": history,
            },
        )
        if not updated:
            # Запись коллекции/истории упала после списания и генерации:
            # возвращаем энергию, как при сбое AI, вместо тихой потери
            logger.error(f"Ошибка сохранения TMA расклада ({spread_key}, tg_id={tg_id})")
            if cost > 0:
                await add_energy_by_account(account_id, cost)
            return _json_error(
                request,
                "Не удалось сохранить расклад (энергия возвращена)",
                status=502,
            )

        asyncio.create_task(_save_generated_tags_bg(tg_id, reading))
        return _json_response(
            request,
            {
                "ok": True,
                "cards": cards_out,
                "reading": reading,
                "balance": int(new_balance),
                "newly_unlocked": newly_unlocked,
            },
        )
    finally:
        await release_distributed_lock(lock_key)


async def handle_tma_promo(request: web.Request) -> web.Response:
    """POST /tg/api/promo — activate a hidden cipher or promo code for the TG user."""
    tg_user, err = _authenticate(request)
    if err is not None or tg_user is None:
        return err  # type: ignore[return-value]

    try:
        body = await request.json()
    except Exception:
        return _json_error(request, "Некорректный JSON", status=400)

    raw_code = str((body or {}).get("code") or "").strip()
    if not raw_code:
        return _json_error(request, "Введи шифр или промокод", status=400)

    tg_id = int(tg_user["id"])
    lock_key = f"tma_promo:{tg_id}"
    if not await acquire_distributed_lock(lock_key, ttl=10):
        return _json_error(request, "Подожди секунду…", status=429)

    try:
        user, user_err = await _load_active_tma_user(request, tg_user)
        if user_err is not None or user is None:
            return user_err  # type: ignore[return-value]

        res = await redeem_promo_for_tg_user(tg_id, user, raw_code)
        if not res.get("ok"):
            return _json_error(
                request,
                str(res.get("message") or "Не удалось активировать шифр"),
                status=int(res.get("status_http") or 400),
            )

        return _json_response(
            request,
            {
                "ok": True,
                "code": res.get("promo_code"),
                "reward": int(res.get("reward") or 0),
                "balance": int(res.get("balance") or 0),
                "message": res.get("message"),
            },
        )
    finally:
        await release_distributed_lock(lock_key)


def register_tma_routes(app: web.Application) -> None:
    """Register all Telegram Mini App REST endpoints on the aiohttp application."""
    app.router.add_route("OPTIONS", "/tg/api/{tail:.*}", handle_tma_options)
    app.router.add_get("/tg/api/me", handle_tma_me)
    app.router.add_post("/tg/api/skin", handle_tma_skin)
    app.router.add_post("/tg/api/daily_bonus", handle_tma_daily_bonus)
    app.router.add_post("/tg/api/card_of_day", handle_tma_card_of_day)
    app.router.add_post("/tg/api/spread", handle_tma_spread)
    app.router.add_post("/tg/api/promo", handle_tma_promo)
