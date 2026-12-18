"""Тайные знания Telegram-бота: Хиромантия (Vision), Окуломантия (Vision), Карта Судьбы, Микро-инсайт, Сонник, Оракул и Мой круг (рефералы)."""

import asyncio
import base64
import datetime
import html
import importlib.util
import json
import os
import tempfile
from io import BytesIO
from typing import Any, Optional

_secret_arts_mod: Any = None


def _get_secret_arts_module() -> Any:
    global _secret_arts_mod
    if _secret_arts_mod is None:
        spec = importlib.util.spec_from_file_location(
            "secret_arts_logic_standalone",
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "modules", "tarot", "secret_arts_logic.py"),
        )
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _secret_arts_mod = mod
    return _secret_arts_mod

import aiohttp
from aiogram import Bot, F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from ai.core import init_session
from ai.sections import generate_section
from ai.logic import (
    DIRECT_GEMINI_API_URL,
    SANITIZATION_TABLE,
    acquire_ai_slot,
    build_model_payload,
    filter_forbidden_content,
    generate_text,
    get_gemini_api_keys,
    is_proxy_location_error,
    proxy_url,
    sanitize_premium_tov,
    sanitize_user_input,
)
from bots.tg.reading_delivery import (
    clear_reading_delivered,
    deliver_reading,
    format_ai_reading,
    reading_was_delivered,
)
from bots.tg.ui import TheatricalLoader, ghost_edit, resolve_asset_path, start_dynamic_typing
from cache import (
    acquire_distributed_lock,
    get_fsm_state,
    get_system_config,
    platform_key,
    release_distributed_lock,
    set_fsm_state,
)
from cards_data import get_card_data
from configs.models import MODELS
from database import (
    add_energy_by_account,
    get_user_by_tg,
    spend_user_balance_by_account,
    update_tg_user,
)
from prompts.base import BASE_SYSTEM_INSTRUCTION
from prompts.personas import SKIN_MAP

router = Router(name="mystic")

PALMISTRY_COST = 1200
OCULOMANCY_COST = 1200
MICRO_INSIGHT_COST = 100
# Единый прайс с VK (спринт 2026-12): dream 1000, oracle 500
DREAM_COST = 1000
ORACLE_COST = 500
REFERRAL_BONUS = 150

_STEP_PALM = "tg_waiting_palm_photo"
_STEP_PALM_2 = "tg_waiting_palm_photo_2"
_STEP_EYE = "tg_waiting_eye_photo"
_STEP_DREAM = "tg_waiting_dream_text"
_STEP_ORACLE = "tg_waiting_oracle_question"
_STEP_SIGIL = "tg_waiting_sigil_wish"
_STEP_ASTRO_GEO = "tg_waiting_astro_geo"

_MYSTIC_PRACTICES: list[dict] = [
    {
        "key": "sigil",
        "title": "🎨 Сигил-Мастер: Генератор знаков",
        "cost": 1000,
        "desc": "Трансформируй сокровенное желание в уникальный графический сигил по канонам практической магии и получи инструкцию активации.",
        "image": "uslugi/Purple_demon_holding_glowing_sigil_202607121938.jpeg",
        "callback": "tg:sigil",
    },
    {
        "key": "egyptian_oracle",
        "title": "🏺 Древний Египетский Оракул",
        "cost": 700,
        "desc": "Свитки Судьбы из Книги Тота: три священных пророчества богов Гелиополя, раскрывающие векторы твоего триумфа и скрытые преграды.",
        "image": "uslugi/Purple_demon_Egyptian_oracle_tarot_202607121938.jpeg",
        "callback": "tg:egyptian_oracle",
    },
    {
        "key": "totem",
        "title": "🐾 Тотемный проводник (Шаман)",
        "cost": 900,
        "desc": "Определение твоего священного животного силы через шаманский выбор стихии, сакральное послание от тотема и советы.",
        "image": "uslugi/Purple_demon_guides_phantom_beast_202607121938.jpeg",
        "callback": "tg:totem",
    },
    {
        "key": "shadow_oracle",
        "title": "👤 Теневой Оракул Лилит",
        "cost": 700,
        "desc": "Встреча с подавленными желаниями и теневой стороной личности по Карлу Юнгу. Трансформация внутренних демонов в ресурс силы.",
        "image": "uslugi/Purple_demon_holding_obsidian_st…_202607121938.jpeg",
        "callback": "tg:shadow_oracle",
    },
    {
        "key": "alchemist",
        "title": "🧪 Цифровой Алхимик",
        "cost": 700,
        "desc": "Расчёт ведущего первоэлемента (Философская Ртуть, Сера или Соль) по дате рождения и персональная формула баланса.",
        "image": "uslugi/Purple_demon_holding_alembic_flask_202607121938.jpeg",
        "callback": "tg:alchemist",
    },
    {
        "key": "karma",
        "title": "🧬 Кармический навигатор",
        "cost": 900,
        "desc": "Тайны прошлых воплощений, кармические уроки и ключ к решению текущих жизненных узлов.",
        "image": "uslugi/Purple_demon_turns_cosmic_wheel_202607121938.jpeg",
        "callback": "tg:karma",
    },
    {
        "key": "astro_geo",
        "title": "🗺 Астро-картография",
        "cost": 900,
        "desc": "Введи любой город или страну и узнай, какие энергии принесёт тебе это место: богатство, любовь, перемены или испытания.",
        "image": "uslugi/Purple_demon_opens_map_202607121938.jpeg",
        "callback": "tg:astro_geo",
    },
    {
        "key": "chrono",
        "title": "⏱ Хроно-прогноз",
        "cost": 700,
        "desc": "Расчёт личных «ведьминских часов» и пиков интуитивной активности на месяц вперёд.",
        "image": "uslugi/Purple_demon_holds_pocket_watch_202607121938.jpeg",
        "callback": "tg:chrono",
    },
    {
        "key": "charoslov",
        "title": "🌾 Славянский Чарослов",
        "cost": 600,
        "desc": "Старообрядческие заговоры, обереги и ведовские практики защиты и привлечения блага на сегодняшний день.",
        "image": "uslugi/Purple_demon_weaving_violet_energy_202607121938.jpeg",
        "callback": "tg:charoslov",
    },
    {
        "key": "oculomancy",
        "title": "👁 Окуломантия: Зеркало души",
        "cost": OCULOMANCY_COST,
        "desc": "Загрузи крупное фото глаза: мультимодальный ИИ считает узоры радужки и выдаст глубокий психологический портрет.",
        "image": "uslugi/Purple_demon_performing_oculomancy_202607121938.jpeg",
        "callback": "tg:oculomancy",
    },
    {
        "key": "palmistry",
        "title": "✋ Хиромантия (по фото ладони)",
        "cost": PALMISTRY_COST,
        "desc": "Чтение судьбы, потенциала, сердца и карьеры по линиям твоих ладоней. Бесплатно с активным VIP.",
        "image": "uslugi/hiro.jpeg",
        "callback": "tg:palmistry",
        "vip_free": True,
    },
    {
        "key": "dream",
        "title": "🌙 Сонник",
        "cost": DREAM_COST,
        "desc": "Толкование снов через призму архетипов и символов подсознания. Бесплатно с активным VIP.",
        "image": "uslugi/dream.jpeg",
        "callback": "tg:dream",
        "vip_free": True,
    },
    {
        "key": "oracle",
        "title": "🔮 Спроси у звезд (Оракул)",
        "cost": ORACLE_COST,
        "desc": "Прямой ответ звёздного Оракула на твой самый волнующий вопрос.",
        "image": "uslugi/Fluffy_pointing_at_constellation_202607122311.jpeg",
        "callback": "tg:oracle",
    },
    {
        "key": "antitaro",
        "title": "🃏 Анти-Таро (Без иллюзий)",
        "cost": 500,
        "desc": "Честный, трезвый взгляд на ситуацию без розовых очков и прямой совет, как действовать прямо сейчас.",
        "image": "uslugi/ANTITARO.jpeg",
        "callback": "tg:antitaro",
    },
    {
        "key": "micro_insight",
        "title": "✨ Быстрый ответ на вопрос",
        "cost": MICRO_INSIGHT_COST,
        "desc": "Быстрый и точный совет твоего Проводника на ближайшие несколько часов.",
        "image": "uslugi/Fluffy_holding_sacred_seal_202607122311.jpeg",
        "callback": "tg:micro_insight",
    },
    {
        "key": "destiny_card",
        "title": "⭐ Карта Судьбы",
        "cost": 0,
        "desc": "Твой главный Старший Аркан по дате рождения и жизненный архетип.",
        "image": "uslugi/WAYLIFE.jpeg",
        "callback": "tg:destiny_card",
    },
]


class _MysticStepFilter(BaseFilter):
    """Фильтр Redis FSM по текущему шагу раздела «Тайные знания»."""

    def __init__(self, expected_step: str) -> None:
        self.expected_step = expected_step

    async def __call__(self, message: Message) -> bool:
        if not message.from_user:
            return False
        if message.text and message.text.startswith("/"):
            return False
        raw = await get_fsm_state(platform_key("tg", message.from_user.id))
        if not raw:
            return False
        try:
            state = json.loads(raw)
            return state.get("step") == self.expected_step
        except Exception:
            return False


def _is_vip(user: Optional[dict]) -> bool:
    """Проверяет активность VIP-подписки по vip_unlimited_expires_at (UTC)."""
    if not user:
        return False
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


def _mystic_carousel_kb(idx: int, practice: dict, effective_cost: int, can_afford: bool) -> InlineKeyboardMarkup:
    total = len(_MYSTIC_PRACTICES)
    prev_idx = (idx - 1) % total
    next_idx = (idx + 1) % total
    cost_label = "Бесплатно" if effective_cost == 0 else f"{effective_cost} ✨"
    rows = [
        [
            InlineKeyboardButton(text="◀️", callback_data=f"tg:mystic:{prev_idx}"),
            InlineKeyboardButton(text=f"{idx + 1} / {total}", callback_data="tg:noop"),
            InlineKeyboardButton(text="▶️", callback_data=f"tg:mystic:{next_idx}"),
        ]
    ]
    if can_afford:
        rows.append([InlineKeyboardButton(text=f"✨ Выбрать ({cost_label})", callback_data=practice["callback"])])
    else:
        rows.append([InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")])
    rows.append([InlineKeyboardButton(text="⬅️ Назад в каталог", callback_data="tg:catalog")])
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _mystic_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Карта Судьбы (Бесплатно)", callback_data="tg:destiny_card")],
            [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
            [InlineKeyboardButton(text="👁 Окуломантия (1200 ✨)", callback_data="tg:oculomancy")],
            [InlineKeyboardButton(text="✋ Хиромантия (1200 ✨)", callback_data="tg:palmistry")],
            [InlineKeyboardButton(text="🌙 Сонник (300 ✨)", callback_data="tg:dream")],
            [InlineKeyboardButton(text="🔮 Оракул (200 ✨)", callback_data="tg:oracle")],
            [InlineKeyboardButton(text="⬅️ Назад в каталог", callback_data="tg:catalog")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _cancel_to_mystic_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад к тайным знаниям", callback_data="tg:mystic")],
        ]
    )


def _insufficient_energy_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")],
            [InlineKeyboardButton(text="⬅️ Назад к тайным знаниям", callback_data="tg:mystic")],
        ]
    )


def _result_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✋ Другая практика", callback_data="tg:mystic")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _format_reading_html(title: str, raw_text: str) -> str:
    safe_body = html.escape(filter_forbidden_content(raw_text).strip())
    if len(safe_body) > 3600:
        safe_body = safe_body[:3600].rstrip() + "…"
    return f"{title}\n\n{safe_body}"


async def _generate_vision_multi(
    prompt: str,
    images_bytes_list: list[bytes],
    skin: str = "olesya",
    mime_type: str = "image/jpeg",
) -> Optional[str]:
    """Отправляет 1 или несколько изображений (inline_data base64) и промпт в Gemini."""
    api_keys = await get_gemini_api_keys()
    if not api_keys:
        logger.error("No Gemini API keys configured for vision")
        return None

    if not await acquire_ai_slot(limit=15, wait=False):
        return "ERROR_RPM_LIMIT"

    tov_instruction = SKIN_MAP.get(skin, SKIN_MAP["olesya"])
    premium_context = (
        "Используй метафоры высокого уровня, но сочетай их с глубоким психологическим и сакральным контекстом. "
        "Твой ответ должен казаться невероятно личным и глубоким. Избегай общих фраз. "
        "Структурируй ответ так, чтобы он был удобен для чтения в мессенджере (короткие абзацы, тире)."
    )
    system_instruction_text = f"{tov_instruction}\n{BASE_SYSTEM_INSTRUCTION}\n{premium_context}"

    parts: list[dict] = [{"text": prompt.strip()}]
    for img_bytes in images_bytes_list:
        if img_bytes:
            parts.append(
                {
                    "inline_data": {
                        "mime_type": mime_type,
                        "data": base64.b64encode(img_bytes).decode("utf-8"),
                    }
                }
            )

    proxy_enabled_raw = await get_system_config("system_config:proxy_enabled", default="1")
    is_proxy_active = proxy_enabled_raw != "0"
    base_api_url = DIRECT_GEMINI_API_URL
    fallback_api_url = proxy_url.rstrip("/") if (is_proxy_active and proxy_url) else None
    fallback_used = False

    session = init_session()
    req_timeout = 60

    for model, version in MODELS:
        payload = build_model_payload(model, parts, system_instruction_text)
        model_timed_out = False
        model_unavailable = False
        for api_key in api_keys:
            attempt = 0
            while attempt < 2:
                url = f"{base_api_url}/{version}/{model}:generateContent?key={api_key}"
                try:
                    async with session.post(
                        url,
                        json=payload,
                        timeout=aiohttp.ClientTimeout(total=req_timeout),
                    ) as resp:
                        if resp.status == 200:
                            res_data = await resp.json()
                            try:
                                resp_parts = res_data["candidates"][0]["content"]["parts"]
                                text = "".join(
                                    p["text"]
                                    for p in resp_parts
                                    if "text" in p and not p.get("thought")
                                )
                                if not text and resp_parts:
                                    text = resp_parts[-1].get("text", "")
                                text = text.replace("*", "").replace("—", "-")
                                text = sanitize_premium_tov(text)
                                text = text.translate(SANITIZATION_TABLE)
                                return text
                            except (KeyError, IndexError):
                                break
                        elif resp.status == 429:
                            break
                        elif resp.status in (500, 502, 503, 504):
                            err_body = await resp.text()
                            logger.warning(
                                f"Vision transient API status {resp.status} on {model} (attempt {attempt + 1}/2): {err_body[:250]}"
                            )
                            if attempt == 0:
                                await asyncio.sleep(0.8)
                                attempt += 1
                                continue
                            break
                        elif resp.status == 404:
                            err_body = await resp.text()
                            logger.warning(f"Vision model not found (404) on {model}: {err_body[:250]}")
                            model_unavailable = True
                            break
                        else:
                            err_body = await resp.text()
                            if not fallback_used and fallback_api_url and base_api_url != fallback_api_url and is_proxy_location_error(resp.status, err_body):
                                logger.warning(
                                    f"Vision direct Gemini API rejected location ({resp.status}) on {model}; falling back to Cloudflare Proxy"
                                )
                                base_api_url = fallback_api_url
                                fallback_used = True
                                attempt = 0
                                continue
                            logger.error(f"Vision API error {resp.status} on {model}: {err_body[:300]}")
                            break
                except asyncio.TimeoutError:
                    model_timed_out = True
                    break
                except aiohttp.ClientError as e:
                    logger.warning(f"Vision network error on {model} (attempt {attempt + 1}/2): {e}")
                    if attempt == 0:
                        await asyncio.sleep(1)
                        attempt += 1
                        continue
                    if not fallback_used and fallback_api_url and base_api_url != fallback_api_url:
                        logger.warning(f"Vision direct network error on {model}; falling back to Cloudflare Proxy")
                        base_api_url = fallback_api_url
                        fallback_used = True
                        attempt = 0
                        continue
                    break
                except Exception as e:
                    logger.error(f"Vision unexpected error on {model}: {e}")
                    break
            if model_timed_out or model_unavailable:
                break

    logger.error("All keys and models exhausted for vision generation")
    return None


async def _generate_vision_text(
    prompt: str,
    image_bytes: bytes,
    skin: str = "olesya",
    mime_type: str = "image/jpeg",
) -> Optional[str]:
    """Отправляет одно изображение и промпт в Gemini через общий мульти-пайплайн."""
    return await _generate_vision_multi(
        prompt=prompt,
        images_bytes_list=[image_bytes],
        skin=skin,
        mime_type=mime_type,
    )


@router.callback_query(F.data == "tg:mystic")
@router.callback_query(F.data.startswith("tg:mystic:"))
async def cb_mystic_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")

    raw = callback.data or ""
    idx = 0
    if raw.startswith("tg:mystic:"):
        tail = raw.split(":", 2)[-1]
        if tail.isdigit():
            idx = int(tail) % len(_MYSTIC_PRACTICES)

    practice = _MYSTIC_PRACTICES[idx]
    user = await get_user_by_tg(tg_id)
    balance = int((user or {}).get("balance") or 0)
    is_vip = _is_vip(user)
    effective_cost = 0 if (practice.get("vip_free") and is_vip) else int(practice["cost"])
    can_afford = effective_cost == 0 or balance >= effective_cost

    if effective_cost == 0:
        cost_line = "✅ <b>Доступно бесплатно</b>" + (" (по VIP)" if practice.get("vip_free") and is_vip else "")
    elif can_afford:
        cost_line = f"✨ Стоимость: <b>{effective_cost} ✨</b> | Баланс: <b>{balance} ✨</b>"
    else:
        cost_line = f"⚠️ Не хватает энергии (нужно <b>{effective_cost} ✨</b>, баланс <b>{balance} ✨</b>)"

    text = (
        f"👁 <b>По фото, ладони и снам ({idx + 1}/{len(_MYSTIC_PRACTICES)})</b>\n\n"
        f"<b>{html.escape(practice['title'])}</b>\n"
        f"{html.escape(practice['desc'])}\n\n"
        f"{cost_line}"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_mystic_carousel_kb(idx, practice, effective_cost, can_afford),
        photo_path=resolve_asset_path(practice["image"]),
        message_id=callback.message.message_id,
    )


def _extract_saved_destiny_card_id(raw: object) -> Optional[int]:
    """Извлекает валидный индекс карты (0..77) из сохранённого destiny_card_data."""
    if raw is None:
        return None
    data = raw
    if isinstance(data, str):
        stripped = data.strip()
        if not stripped:
            return None
        if stripped.isdigit():
            idx = int(stripped)
            return idx if 0 <= idx <= 77 else None
        try:
            data = json.loads(stripped)
        except Exception:
            return None
    if isinstance(data, int):
        return data if 0 <= data <= 77 else None
    if isinstance(data, dict):
        for key in ("card_id", "id", "index"):
            val = data.get(key)
            if isinstance(val, int) and 0 <= val <= 77:
                return val
            if isinstance(val, str) and val.strip().isdigit():
                idx = int(val.strip())
                if 0 <= idx <= 77:
                    return idx
    return None


def _compute_destiny_card_id(tg_id: int, birth_date: Optional[str]) -> int:
    """Детерминированно вычисляет индекс Старшего Аркана (0..21) по сумме цифр даты рождения."""
    digits = [int(ch) for ch in str(birth_date or "") if ch.isdigit()]
    if digits:
        return sum(digits) % 22
    return tg_id % 22


@router.callback_query(F.data == "tg:destiny_card")
async def cb_destiny_card(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    card_id = _extract_saved_destiny_card_id(user.get("destiny_card_data"))
    if card_id is None:
        card_id = _compute_destiny_card_id(tg_id, user.get("birth_date"))
        await update_tg_user(tg_id, {"destiny_card_data": {"card_id": card_id}})

    card = get_card_data(card_id) or {}
    card_name = html.escape(str(card.get("name") or f"Аркан {card_id}"))
    subtitle = str(card.get("subtitle") or "").strip()
    description = html.escape(str(card.get("description") or "Энергия этого Аркана сопровождает твой жизненный путь."))

    subtitle_line = f"<i>{html.escape(subtitle)}</i>\n\n" if subtitle else "\n"
    birth_note = (
        f"📅 Дата рождения: <b>{html.escape(str(user['birth_date']))}</b>\n\n"
        if user.get("birth_date")
        else ""
    )
    text = (
        "⭐ <b>Твоя Карта Судьбы</b>\n\n"
        f"{birth_note}"
        f"🃏 <b>{card_name}</b>\n"
        f"{subtitle_line}"
        f"{description}"
    )

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_result_kb(),
        photo_path=resolve_asset_path(f"cards/{card_id}.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:micro_insight")
async def cb_micro_insight(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"mystic:micro_insight:{account_id}"

    if not await acquire_distributed_lock(lock_key, ttl=45):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⏳ Микро-инсайт уже настраивается, подожди пару секунд ✨",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    charged = False
    try:
        new_balance = await spend_user_balance_by_account(account_id, MICRO_INSIGHT_COST)
        if new_balance is None:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                f"⚠️ Недостаточно энергии для Микро-инсайта (нужно <b>{MICRO_INSIGHT_COST} ✨</b>).",
                reply_markup=_insufficient_energy_kb(),
                message_id=callback.message.message_id,
            )
            return
        charged = True
        await clear_reading_delivered(tg_id, "micro_insight")

        await start_dynamic_typing(callback.bot, callback.message.chat.id)

        skin = user.get("active_skin") or "olesya"
        name = user.get("first_name") or "Путник"
        birth = user.get("birth_date") or "не указана"

        prompt = (
            f"Дай короткий, точный и практичный микро-инсайт на ближайшие несколько часов для пользователя {name} "
            f"(дата рождения: {birth}).\n"
            "Сфокусируйся на одном главном настрое, на одном действии, которое стоит сделать, и одном моменте, "
            "которого лучше избегать. Без воды и общих фраз — чётко и по делу (до 700 символов)."
        )

        insight = await generate_text(prompt=prompt, skin=skin)
        if not insight or insight in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            raise RuntimeError(f"Micro-insight generation failed: {insight}")

        await deliver_reading(
            callback.bot,
            callback.message.chat.id,
            tg_id,
            section="micro_insight",
            title="✨ Микро-инсайт на ближайшие часы",
            reading_text=insight,
            skin_key=skin,
            user_name=user.get("first_name") or "Путник",
            birth_info=user.get("birth_date") or "—",
            basis_lines=[f"Энергетический срез момента", f"Проводник: {skin}"],
        )
    except Exception as e:
        logger.error(f"Micro-insight error for tg_id={tg_id}: {e}")
        _delivered = await reading_was_delivered(tg_id, "micro_insight")
        if charged and not _delivered:
            await add_energy_by_account(account_id, MICRO_INSIGHT_COST)
        elif _delivered:
            logger.warning(f"Micro-insight already delivered to tg_id={tg_id} - refund suppressed")
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            ("✦ Разбор уже доставлен выше в чате ✨" if _delivered else "Звёзды сегодня туманны, попробуй через минуту. Энергия возвращена на баланс ✨"),
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:oculomancy")
async def cb_oculomancy_start(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    balance = int(user.get("balance") or 0)
    if balance < OCULOMANCY_COST:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"⚠️ Для Окуломантии нужно <b>{OCULOMANCY_COST} ✨</b>.\n"
            f"Твой баланс: <b>{balance} ✨</b>.",
            reply_markup=_insufficient_energy_kb(),
            message_id=callback.message.message_id,
        )
        return

    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _STEP_EYE}),
        ttl=1800,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "👁 <b>Окуломантия — чтение по глазам</b>\n\n"
        f"Стоимость: <b>{OCULOMANCY_COST} ✨</b>\n\n"
        "Пришли <b>крупное чёткое фото своего глаза</b> (радужки и взгляда) при хорошем освещении.",
        reply_markup=_cancel_to_mystic_kb(),
        photo_path=resolve_asset_path("uslugi/Purple_demon_performing_oculomancy_202607121938.jpeg"),
        message_id=callback.message.message_id,
    )


@router.message(_MysticStepFilter(_STEP_EYE), F.photo)
async def msg_oculomancy_photo(message: Message) -> None:
    if not message.from_user or not message.bot or not message.photo:
        return

    tg_id = message.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")

    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"mystic:eye:{account_id}"

    if not await acquire_distributed_lock(lock_key, ttl=60):
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⏳ Твой взгляд уже считывается, подожди несколько секунд ✨",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    charged = False
    try:
        new_balance = await spend_user_balance_by_account(account_id, OCULOMANCY_COST)
        if new_balance is None:
            await ghost_edit(
                message.bot,
                message.chat.id,
                f"⚠️ Недостаточно энергии для Окуломантии (нужно <b>{OCULOMANCY_COST} ✨</b>).",
                reply_markup=_insufficient_energy_kb(),
            )
            return
        charged = True
        await clear_reading_delivered(tg_id, "oculomancy")

        buf = BytesIO()
        await message.bot.download(message.photo[-1], destination=buf)
        image_bytes = buf.getvalue()
        if not image_bytes:
            raise RuntimeError("Empty image bytes downloaded from Telegram")

        skin = user.get("active_skin") or "olesya"
        name = user.get("first_name") or "Путник"
        birth = user.get("birth_date") or "не указана"

        prompt = (
            f"Проведи глубокий разбор окуломантии (чтение по глазам и радужке) для пользователя {name} "
            f"(дата рождения: {birth}).\n"
            "Опиши характер, внутреннюю силу, текущее эмоциональное состояние, скрытые таланты и энергетический "
            "посыл взгляда по деталям радужки, формы и глубины глаз. Дай бережный, точный совет.\n"
            "Если на фото не видно глаза или изображение слишком размыто, честно и мягко скажи об этом.\n"
            "Пиши живым русским языком, без markdown-звёздочек (до 2500 символов)."
        )

        async with TheatricalLoader(message.bot, message.chat.id):
            reading = await _generate_vision_text(prompt=prompt, image_bytes=image_bytes, skin=skin)
        if not reading or reading in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            raise RuntimeError(f"Oculomancy vision failed: {reading}")

        await deliver_reading(
            message.bot,
            message.chat.id,
            tg_id,
            section="oculomancy",
            title="👁 Окуломантия — чтение по глазам",
            reading_text=reading,
            skin_key=skin,
            user_name=user.get("first_name") or "Путник",
            birth_info=user.get("birth_date") or "—",
            basis_lines=["Анализ фотографии глаза (радужка, взгляд, форма)"],
        )
    except Exception as e:
        logger.error(f"Oculomancy error for tg_id={tg_id}: {e}")
        _delivered = await reading_was_delivered(tg_id, "oculomancy")
        if charged and not _delivered:
            await add_energy_by_account(account_id, OCULOMANCY_COST)
        elif _delivered:
            logger.warning(f"Oculomancy already delivered to tg_id={tg_id} - refund suppressed")
        await ghost_edit(
            message.bot,
            message.chat.id,
            ("✦ Разбор уже доставлен выше в чате ✨" if _delivered else "Звёзды сегодня туманны, попробуй через минуту. Энергия возвращена на баланс ✨"),
            reply_markup=_cancel_to_mystic_kb(),
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:palmistry")
async def cb_palmistry_start(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    is_vip = _is_vip(user)
    cost = 0 if is_vip else PALMISTRY_COST
    balance = int(user.get("balance") or 0)

    if cost > 0 and balance < cost:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"⚠️ Для разбора по руке нужно <b>{cost} ✨</b>.\n"
            f"Твой баланс: <b>{balance} ✨</b>.",
            reply_markup=_insufficient_energy_kb(),
            message_id=callback.message.message_id,
        )
        return

    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _STEP_PALM}),
        ttl=1800,
    )
    price_line = "👑 По VIP-подписке — <b>бесплатно</b>" if is_vip else f"Стоимость: <b>{cost} ✨</b>"
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "✋ <b>Хиромантия — чтение линий судьбы</b>\n\n"
        f"{price_line}\n\n"
        "Пришли <b>чёткое фото первой ладони</b> (например, левой) при хорошем освещении, чтобы были видны основные линии.\n"
        "После этого ты сможешь добавить фото второй ладони или запустить анализ по одной.",
        reply_markup=_cancel_to_mystic_kb(),
        message_id=callback.message.message_id,
    )


def _palmistry_second_photo_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Хватит 1 фото", callback_data="tg:palm_analyze_one")],
            [InlineKeyboardButton(text="⬅️ Назад к тайным знаниям", callback_data="tg:mystic")],
        ]
    )


def _decode_palm_photos_from_fsm(raw: Optional[str]) -> list[bytes]:
    if not raw:
        return []
    try:
        state = json.loads(raw)
        b64_list = state.get("photos") or []
        result: list[bytes] = []
        for item in b64_list:
            if isinstance(item, str) and item:
                result.append(base64.b64decode(item))
        return result
    except Exception:
        return []


async def _run_palmistry_analysis(
    bot: Bot,
    chat_id: int,
    tg_id: int,
    images_bytes_list: list[bytes],
    message_id: Optional[int] = None,
) -> None:
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            bot,
            chat_id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=message_id,
        )
        return

    account_id = str(user["account_id"])
    cost = 0 if _is_vip(user) else PALMISTRY_COST
    lock_key = f"mystic:palm:{account_id}"

    if not await acquire_distributed_lock(lock_key, ttl=60):
        await ghost_edit(
            bot,
            chat_id,
            "⏳ Твои ладони уже считываются, подожди несколько секунд ✨",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=message_id,
        )
        return

    charged = False
    try:
        if cost > 0:
            new_balance = await spend_user_balance_by_account(account_id, cost)
            if new_balance is None:
                await ghost_edit(
                    bot,
                    chat_id,
                    f"⚠️ Недостаточно энергии для хиромантии (нужно <b>{cost} ✨</b>).",
                    reply_markup=_insufficient_energy_kb(),
                    message_id=message_id,
                )
                return
            charged = True
            await clear_reading_delivered(tg_id, "palmistry")

        skin = user.get("active_skin") or "olesya"
        name = user.get("first_name") or "Путник"
        birth = user.get("birth_date") or "не указана"

        if len(images_bytes_list) >= 2:
            prompt = (
                f"Проведи глубокий разбор хиромантии по двум фотографиям ладоней (левой и правой) для пользователя {name} "
                f"(дата рождения: {birth}).\n"
                "Сравни врождённый потенциал и заложенные черты с тем, как человек реализует себя в действии. "
                "Опиши главные линии: Линию Жизни, Линию Ума, Линию Сердца, Линию Судьбы (если видна), "
                "а также форму ладоней и особые знаки. Дай бережные, практичные ориентиры и совет.\n"
                "Если на одном из фото не видно ладони или оно слишком размыто, честно и мягко скажи об этом.\n"
                "Пиши живым русским языком, без markdown-звёздочек (до 2500 символов)."
            )
        else:
            prompt = (
                f"Проведи глубокий разбор хиромантии по фотографии ладони для пользователя {name} "
                f"(дата рождения: {birth}).\n"
                "Опиши главные линии: Линию Жизни, Линию Ума, Линию Сердца, Линию Судьбы (если видна), "
                "а также форму ладони и особые знаки. Дай бережные, практичные ориентиры и совет.\n"
                "Если на фото не видно ладони или она слишком размыта, честно и мягко скажи об этом.\n"
                "Пиши живым русским языком, без markdown-звёздочек (до 2500 символов)."
            )

        async with TheatricalLoader(bot, chat_id):
            reading = await _generate_vision_multi(
                prompt=prompt,
                images_bytes_list=images_bytes_list,
                skin=skin,
            )
        if not reading or reading in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            raise RuntimeError(f"Vision generation failed: {reading}")

        await update_tg_user(
            tg_id,
            {"rituals_count": int(user.get("rituals_count") or 0) + 1},
        )
        await deliver_reading(
            bot,
            chat_id,
            tg_id,
            section="palmistry",
            title="✋ Чтение линий ладони",
            reading_text=reading,
            skin_key=skin,
            user_name=user.get("first_name") or "Путник",
            birth_info=user.get("birth_date") or "—",
            basis_lines=[f"Анализ линий и холмов по {len(images_bytes_list)} фото ладони"],
        )
    except Exception as e:
        logger.error(f"Palmistry error for tg_id={tg_id}: {e}")
        _delivered = await reading_was_delivered(tg_id, "palmistry")
        if charged and cost > 0 and not _delivered:
            await add_energy_by_account(account_id, cost)
        elif _delivered:
            logger.warning(f"Palmistry already delivered to tg_id={tg_id} - refund suppressed")
        await ghost_edit(
            bot,
            chat_id,
            ("✦ Разбор уже доставлен выше в чате ✨" if _delivered else "Звёзды сегодня туманны, попробуй через минуту. Энергия возвращена на баланс ✨"),
            reply_markup=_cancel_to_mystic_kb(),
            message_id=message_id,
        )
    finally:
        await release_distributed_lock(lock_key)


@router.message(_MysticStepFilter(_STEP_PALM), F.photo)
async def msg_palmistry_photo(message: Message) -> None:
    if not message.from_user or not message.bot or not message.photo:
        return

    tg_id = message.from_user.id
    file_id_1 = message.photo[-1].file_id
    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _STEP_PALM_2, "file_ids": [file_id_1]}),
        ttl=1800,
    )
    await ghost_edit(
        message.bot,
        message.chat.id,
        "✋ Первая ладонь принята! Теперь отправь фото второй ладони (или нажми кнопку ниже для анализа по одной ладони):",
        reply_markup=_palmistry_second_photo_kb(),
    )


async def _load_palm_photos_from_fsm(bot: Bot, raw: Optional[str]) -> list[bytes]:
    if not raw:
        return []
    try:
        state = json.loads(raw)
    except Exception:
        return []
    if not isinstance(state, dict):
        return []
    file_ids = state.get("file_ids")
    if isinstance(file_ids, list) and file_ids:
        result: list[bytes] = []
        for fid in file_ids:
            try:
                buf = BytesIO()
                await bot.download(str(fid), destination=buf)
                data = buf.getvalue()
                if data:
                    result.append(data)
            except Exception as e:
                logger.warning(f"Failed to download palm file_id={fid}: {e}")
        return result
    return _decode_palm_photos_from_fsm(raw)


@router.message(_MysticStepFilter(_STEP_PALM_2), F.photo)
async def msg_palmistry_photo_2(message: Message) -> None:
    if not message.from_user or not message.bot or not message.photo:
        return

    tg_id = message.from_user.id
    raw = await get_fsm_state(platform_key("tg", tg_id))
    images_bytes_list = await _load_palm_photos_from_fsm(message.bot, raw)
    await set_fsm_state(platform_key("tg", tg_id), "")

    buf = BytesIO()
    await message.bot.download(message.photo[-1], destination=buf)
    image_bytes_2 = buf.getvalue()
    if image_bytes_2:
        images_bytes_list.append(image_bytes_2)

    if not images_bytes_list:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Не удалось загрузить фото. Попробуй начать хиромантию заново.",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    await _run_palmistry_analysis(message.bot, message.chat.id, tg_id, images_bytes_list)


@router.callback_query(F.data == "tg:palm_analyze_one")
async def cb_palmistry_analyze_one(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    raw = await get_fsm_state(platform_key("tg", tg_id))
    images_bytes_list = await _load_palm_photos_from_fsm(callback.bot, raw)
    await set_fsm_state(platform_key("tg", tg_id), "")

    if not images_bytes_list:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Сессия хиромантии истекла. Начни заново.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    await _run_palmistry_analysis(
        callback.bot,
        callback.message.chat.id,
        tg_id,
        images_bytes_list,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:dream")
async def cb_dream_start(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    is_vip = _is_vip(user)
    cost = 0 if is_vip else DREAM_COST
    balance = int(user.get("balance") or 0)

    if cost > 0 and balance < cost:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"⚠️ Для толкования сна нужно <b>{cost} ✨</b>.\n"
            f"Твой баланс: <b>{balance} ✨</b>.",
            reply_markup=_insufficient_energy_kb(),
            message_id=callback.message.message_id,
        )
        return

    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _STEP_DREAM}),
        ttl=1800,
    )
    price_line = "👑 По VIP-подписке — <b>бесплатно</b>" if is_vip else f"Стоимость: <b>{cost} ✨</b>"
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🌙 <b>Сонник — толкование сновидений</b>\n\n"
        f"{price_line}\n\n"
        "Опиши свой сон в одном сообщении: ключевые образы, эмоции и детали, которые запомнились.",
        reply_markup=_cancel_to_mystic_kb(),
        message_id=callback.message.message_id,
    )


@router.message(_MysticStepFilter(_STEP_DREAM), F.text)
async def msg_dream_text(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    tg_id = message.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")

    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    account_id = str(user["account_id"])
    cost = 0 if _is_vip(user) else DREAM_COST
    lock_key = f"mystic:dream:{account_id}"

    if not await acquire_distributed_lock(lock_key, ttl=45):
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⏳ Сон уже расшифровывается, подожди пару секунд ✨",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    charged = False
    try:
        if cost > 0:
            new_balance = await spend_user_balance_by_account(account_id, cost)
            if new_balance is None:
                await ghost_edit(
                    message.bot,
                    message.chat.id,
                    f"⚠️ Недостаточно энергии для толкования сна (нужно <b>{cost} ✨</b>).",
                    reply_markup=_insufficient_energy_kb(),
                )
                return
            charged = True
            await clear_reading_delivered(tg_id, "dream")

        clean_dream = sanitize_user_input(message.text)
        skin = user.get("active_skin") or "olesya"
        name = user.get("first_name") or "Путник"

        prompt = (
            f"Пользователь {name} просит истолковать сон.\n"
            f"Сон: «{clean_dream}»\n\n"
            "Раскрой символику ключевых образов сна через психологический и эзотерический контекст, "
            "объясни, что подсознание пытается донести, и дай мягкий совет на ближайшие дни (до 2200 символов)."
        )

        async with TheatricalLoader(message.bot, message.chat.id):
            reading = await generate_text(prompt=prompt, skin=skin)
        if not reading or reading in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            raise RuntimeError(f"Dream generation failed: {reading}")

        await update_tg_user(
            tg_id,
            {
                "dreams_analyzed_count": int(user.get("dreams_analyzed_count") or 0) + 1,
                "rituals_count": int(user.get("rituals_count") or 0) + 1,
            },
        )
        await deliver_reading(
            message.bot,
            message.chat.id,
            tg_id,
            section="dream",
            title="🌙 Толкование сна",
            reading_text=reading,
            skin_key=skin,
            user_name=user.get("first_name") or "Путник",
            birth_info=user.get("birth_date") or "—",
            basis_lines=["Разбор символов и сюжета сна"],
        )
    except Exception as e:
        logger.error(f"Dream error for tg_id={tg_id}: {e}")
        _delivered = await reading_was_delivered(tg_id, "dream")
        if charged and cost > 0 and not _delivered:
            await add_energy_by_account(account_id, cost)
        elif _delivered:
            logger.warning(f"Dream already delivered to tg_id={tg_id} - refund suppressed")
        await ghost_edit(
            message.bot,
            message.chat.id,
            ("✦ Разбор уже доставлен выше в чате ✨" if _delivered else "Звёзды сегодня туманны, попробуй через минуту. Энергия возвращена на баланс ✨"),
            reply_markup=_cancel_to_mystic_kb(),
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:oracle")
async def cb_oracle_start(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=callback.message.message_id,
        )
        return

    balance = int(user.get("balance") or 0)
    if balance < ORACLE_COST:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"⚠️ Для обращения к Оракулу нужно <b>{ORACLE_COST} ✨</b>.\n"
            f"Твой баланс: <b>{balance} ✨</b>.",
            reply_markup=_insufficient_energy_kb(),
            message_id=callback.message.message_id,
        )
        return

    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _STEP_ORACLE}),
        ttl=1800,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🔮 <b>Оракул — прямой ответ судьбы</b>\n\n"
        f"Стоимость: <b>{ORACLE_COST} ✨</b>\n\n"
        "Сформулируй свой самый важный вопрос в одном сообщении, и Оракул даст ясный ориентир.",
        reply_markup=_cancel_to_mystic_kb(),
        message_id=callback.message.message_id,
    )


@router.message(_MysticStepFilter(_STEP_ORACLE), F.text)
async def msg_oracle_question(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    tg_id = message.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")

    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"mystic:oracle:{account_id}"

    if not await acquire_distributed_lock(lock_key, ttl=45):
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⏳ Оракул уже настраивается на твой вопрос, подожди пару секунд ✨",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    charged = False
    try:
        new_balance = await spend_user_balance_by_account(account_id, ORACLE_COST)
        if new_balance is None:
            await ghost_edit(
                message.bot,
                message.chat.id,
                f"⚠️ Недостаточно энергии для вопроса Оракулу (нужно <b>{ORACLE_COST} ✨</b>).",
                reply_markup=_insufficient_energy_kb(),
            )
            return
        charged = True
        await clear_reading_delivered(tg_id, "oracle")

        clean_question = sanitize_user_input(message.text)
        skin = user.get("active_skin") or "olesya"
        name = user.get("first_name") or "Путник"
        birth = user.get("birth_date") or "не указана"

        prompt = (
            f"Пользователь {name} (дата рождения: {birth}) задаёт личный вопрос звёздному Оракулу.\n"
            f"Вопрос: «{clean_question}»\n\n"
            "Дай глубокий, ясный и поддерживающий ответ: что происходит в потоке ситуации сейчас, "
            "на что обратить внимание и какой шаг принесёт лучший результат (до 2000 символов)."
        )

        async with TheatricalLoader(message.bot, message.chat.id):
            answer = await generate_text(prompt=prompt, skin=skin)
        if not answer or answer in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            raise RuntimeError(f"Oracle generation failed: {answer}")

        await deliver_reading(
            message.bot,
            message.chat.id,
            tg_id,
            section="oracle",
            title="🔮 Ответ Оракула",
            reading_text=answer,
            skin_key=skin,
            user_name=user.get("first_name") or "Путник",
            birth_info=user.get("birth_date") or "—",
            basis_lines=["Прямой запрос к Оракулу"],
        )
    except Exception as e:
        logger.error(f"Oracle error for tg_id={tg_id}: {e}")
        _delivered = await reading_was_delivered(tg_id, "oracle")
        if charged and not _delivered:
            await add_energy_by_account(account_id, ORACLE_COST)
        elif _delivered:
            logger.warning(f"Oracle already delivered to tg_id={tg_id} - refund suppressed")
        await ghost_edit(
            message.bot,
            message.chat.id,
            ("✦ Разбор уже доставлен выше в чате ✨" if _delivered else "Звёзды сегодня туманны, попробуй через минуту. Энергия возвращена на баланс ✨"),
            reply_markup=_cancel_to_mystic_kb(),
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:referral")
async def cb_referral(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    refs_count = int((user or {}).get("active_referrals_count") or 0)
    bot_username = os.getenv("TG_BOT_USERNAME", "").strip().lstrip("@")

    if bot_username:
        ref_link = f"https://t.me/{bot_username}?start=ref_{tg_id}"
        link_block = f"🔗 Твоя пригласительная ссылка:\n<code>{html.escape(ref_link)}</code>"
    else:
        link_block = "⚠️ Ссылка появится, как только будет задан <code>TG_BOT_USERNAME</code>."

    text = (
        "👥 <b>Мой круг — приглашение друзей</b>\n\n"
        f"За каждого друга, который перейдёт по твоей ссылке и запустит бота, ты получаешь <b>+{REFERRAL_BONUS} ✨</b> энергии!\n\n"
        f"👤 Приглашено друзей: <b>{refs_count}</b>\n\n"
        f"{link_block}"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_result_kb(),
        photo_path=resolve_asset_path("uslugi/syndicate.jpeg"),
        message_id=callback.message.message_id,
    )


# --- Расширенные практики (Сигил-Мастер, Египетский/Теневой оракул, Шаман-Тотем, Алхимик, Карма, Астро-гео, Хроно, Чарослов, Анти-Таро) ---

async def _run_secret_art_section(
    bot: Bot,
    chat_id: int,
    tg_id: int,
    *,
    section: str,
    title: str,
    cost: int,
    partner_date: str = "",
    message_id: Optional[int] = None,
    basis_lines: Optional[list[str]] = None,
) -> None:
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            bot,
            chat_id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=message_id,
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"mystic:{section}:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=90):
        await ghost_edit(
            bot,
            chat_id,
            "⏳ Ритуал уже выполняется, подожди немного ✨",
            reply_markup=_cancel_to_mystic_kb(),
            message_id=message_id,
        )
        return

    charged = False
    try:
        if cost > 0:
            new_balance = await spend_user_balance_by_account(account_id, cost)
            if new_balance is None:
                await ghost_edit(
                    bot,
                    chat_id,
                    f"⚠️ Недостаточно энергии (нужно <b>{cost} ✨</b>).",
                    reply_markup=_insufficient_energy_kb(),
                    message_id=message_id,
                )
                return
            charged = True
            await clear_reading_delivered(tg_id, section)

        await start_dynamic_typing(bot, chat_id)
        async with TheatricalLoader(bot, chat_id):
            skin = user.get("active_skin") or "olesya"
            raw_result = await generate_section(
                section=section,
                first_name=user.get("first_name") or "Путник",
                date=user.get("birth_date") or "",
                time=user.get("birth_time") or "",
                city=user.get("birth_city") or "",
                partner_date=partner_date,
                skin=skin,
                purchased_skins=user.get("purchased_skins"),
                return_json=True,
            )
            reading = format_ai_reading(raw_result)
            if not reading:
                raise RuntimeError(f"Secret art generation failed for {section}: {raw_result}")

        await update_tg_user(
            tg_id,
            {"rituals_count": int(user.get("rituals_count") or 0) + 1},
        )
        await deliver_reading(
            bot,
            chat_id,
            tg_id,
            section=section,
            title=title,
            reading_text=reading,
            skin_key=skin,
            user_name=user.get("first_name") or "Путник",
            birth_info=user.get("birth_date") or "—",
            basis_lines=basis_lines or [f"Проводник: {skin}"],
        )
    except Exception as e:
        logger.error(f"TG {section} failed for tg_id={tg_id}: {e}")
        _delivered = await reading_was_delivered(tg_id, section)
        if charged and cost > 0 and not _delivered:
            await add_energy_by_account(account_id, cost)
        elif _delivered:
            logger.warning(f"TG {section} already delivered to tg_id={tg_id} - refund suppressed")
        await ghost_edit(
            bot,
            chat_id,
            ("✦ Разбор уже доставлен выше в чате ✨" if _delivered else "Звёзды сегодня туманны, попробуй через минуту. Энергия возвращена."),
            reply_markup=_cancel_to_mystic_kb(),
            message_id=message_id,
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:sigil")
async def cb_sigil_start(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    balance = int((user or {}).get("balance") or 0)
    if balance < 1000:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"⚠️ Для Сигил-Мастера нужно <b>1000 ✨</b> (баланс: <b>{balance} ✨</b>).",
            reply_markup=_insufficient_energy_kb(),
            message_id=callback.message.message_id,
        )
        return
    await set_fsm_state(platform_key("tg", tg_id), json.dumps({"step": _STEP_SIGIL}), ttl=600)
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🎨 <b>Сигил-Мастер (1000 ✨)</b>\n\n"
        "Опиши своё сокровенное желание одним или несколькими предложениями — я создам уникальный графический сигил и инструкцию активации:",
        reply_markup=_cancel_to_mystic_kb(),
        photo_path=resolve_asset_path("uslugi/Purple_demon_holding_glowing_sigil_202607121938.jpeg"),
        message_id=callback.message.message_id,
    )


@router.message(_MysticStepFilter(_STEP_SIGIL))
async def msg_sigil_wish(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return
    wish_text = message.text.strip()
    if len(wish_text) < 5:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "Опиши желание чуть подробнее (хотя бы 5 символов), чтобы начертить точный сигил.",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    tg_id = message.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Профиль не найден. Нажми /start.",
            reply_markup=_cancel_to_mystic_kb(),
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"mystic:sigil:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=90):
        await ghost_edit(message.bot, message.chat.id, "⏳ Сигил уже создаётся...", reply_markup=_cancel_to_mystic_kb())
        return

    await set_fsm_state(platform_key("tg", tg_id), "")
    charged = False
    tmp_file = tempfile.NamedTemporaryFile(prefix=f"sigil_tg_{tg_id}_", suffix=".png", delete=False)
    sigil_path = tmp_file.name
    tmp_file.close()
    clean_wish = sanitize_user_input(wish_text)
    try:
        new_balance = await spend_user_balance_by_account(account_id, 1000)
        if new_balance is None:
            await ghost_edit(
                message.bot,
                message.chat.id,
                "⚠️ Недостаточно энергии для Сигил-Мастера (нужно <b>1000 ✨</b>).",
                reply_markup=_insufficient_energy_kb(),
            )
            return
        charged = True
        await clear_reading_delivered(tg_id, "sigil")

        await start_dynamic_typing(message.bot, message.chat.id)
        async with TheatricalLoader(message.bot, message.chat.id):
            secret_arts_mod = _get_secret_arts_module()
            generate_sigil_image = secret_arts_mod.generate_sigil_image

            await asyncio.to_thread(generate_sigil_image, clean_wish, sigil_path)
            skin = user.get("active_skin") or "olesya"
            raw_result = await generate_section(
                section="sigil",
                first_name=user.get("first_name") or "Путник",
                date=user.get("birth_date") or "",
                time=user.get("birth_time") or "",
                city=user.get("birth_city") or "",
                partner_date=clean_wish,
                skin=skin,
                purchased_skins=user.get("purchased_skins"),
                return_json=True,
            )
            reading = format_ai_reading(raw_result)
            if not reading:
                raise RuntimeError(f"Sigil generation failed: {raw_result}")

        await update_tg_user(tg_id, {"rituals_count": int(user.get("rituals_count") or 0) + 1})

        if os.path.exists(sigil_path):
            from aiogram.types import FSInputFile

            await message.bot.send_photo(
                chat_id=message.chat.id,
                photo=FSInputFile(sigil_path),
                caption=f"🎨 <b>Твой личный сигил готов!</b>\n<i>Запрос: «{html.escape(wish_text[:120])}»</i>",
            )

        await deliver_reading(
            message.bot,
            message.chat.id,
            tg_id,
            section="sigil",
            title="🎨 Сигил-Мастер: Активация знака",
            reading_text=reading,
            skin_key=skin,
            user_name=user.get("first_name") or "Путник",
            birth_info=user.get("birth_date") or "—",
            basis_lines=[f"Намерение: {wish_text[:100]}"],
        )
    except Exception as e:
        logger.error(f"TG sigil failed for tg_id={tg_id}: {e}")
        _delivered = await reading_was_delivered(tg_id, "sigil")
        if charged and not _delivered:
            await add_energy_by_account(account_id, 1000)
        elif _delivered:
            logger.warning(f"TG sigil already delivered to tg_id={tg_id} - refund suppressed")
        await ghost_edit(
            message.bot,
            message.chat.id,
            ("✦ Разбор уже доставлен выше в чате ✨" if _delivered else "Звёзды сегодня туманны, попробуй через минуту. Энергия возвращена."),
            reply_markup=_cancel_to_mystic_kb(),
        )
    finally:
        if os.path.exists(sigil_path):
            try:
                os.remove(sigil_path)
            except Exception:
                pass
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:astro_geo")
async def cb_astro_geo_start(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    balance = int((user or {}).get("balance") or 0)
    if balance < 900:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"⚠️ Для Астро-картографии нужно <b>900 ✨</b> (баланс: <b>{balance} ✨</b>).",
            reply_markup=_insufficient_energy_kb(),
            message_id=callback.message.message_id,
        )
        return
    await set_fsm_state(platform_key("tg", tg_id), json.dumps({"step": _STEP_ASTRO_GEO}), ttl=600)
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🗺 <b>Астро-картография (900 ✨)</b>\n\n"
        "Напиши город или страну, которые хочешь проверить на влияние планетарных линий (например: <i>Бали, Москва, Стамбул</i>):",
        reply_markup=_cancel_to_mystic_kb(),
        photo_path=resolve_asset_path("uslugi/Purple_demon_opens_map_202607121938.jpeg"),
        message_id=callback.message.message_id,
    )


@router.message(_MysticStepFilter(_STEP_ASTRO_GEO))
async def msg_astro_geo(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return
    location = sanitize_user_input(message.text.strip()[:120])
    if len(location) < 2:
        await ghost_edit(message.bot, message.chat.id, "Введи корректное название города или страны.", reply_markup=_cancel_to_mystic_kb())
        return
    tg_id = message.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")
    await _run_secret_art_section(
        message.bot,
        message.chat.id,
        tg_id,
        section="astro_geo",
        title=f"🗺 Астро-картография: {location}",
        cost=900,
        partner_date=location,
        basis_lines=[f"Локация: {location}"],
    )


@router.callback_query(F.data == "tg:totem")
async def cb_totem_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.message or not callback.bot:
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🐺 Лес и Земля (Сила и Опора)", callback_data="tg:totem_pick:Лес и Земля")],
            [InlineKeyboardButton(text="🦅 Небо и Ветер (Ясность и Полёт)", callback_data="tg:totem_pick:Небо и Ветер")],
            [InlineKeyboardButton(text="🐋 Вода и Глубина (Интуиция)", callback_data="tg:totem_pick:Вода и Глубина")],
            [InlineKeyboardButton(text="🐆 Огонь и Тень (Воля и Страсть)", callback_data="tg:totem_pick:Огонь и Тень")],
            [InlineKeyboardButton(text="⬅️ Назад к практикам", callback_data="tg:mystic")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🐾 <b>Тотемный проводник (900 ✨)</b>\n\n"
        "Какая шаманская стихия сейчас откликается в тебе сильнее всего?",
        reply_markup=kb,
        photo_path=resolve_asset_path("uslugi/Purple_demon_guides_phantom_beast_202607121938.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:totem_pick:"))
async def cb_totem_pick(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    choice = sanitize_user_input((callback.data or "").split(":", 2)[-1])[:60]
    allowed_totem = {"Лес и Земля", "Небо и Ветер", "Вода и Глубина", "Огонь и Тень"}
    if choice not in allowed_totem:
        choice = "Лес и Земля"
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="totem",
        title="🐾 Тотемный проводник",
        cost=900,
        partner_date=f"Выбор стихии: {choice}",
        message_id=callback.message.message_id,
        basis_lines=[f"Стихия: {choice}"],
    )


@router.callback_query(F.data == "tg:karma")
async def cb_karma_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.message or not callback.bot:
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💞 Любовь и союзы", callback_data="tg:karma_pick:Любовь и союзы")],
            [InlineKeyboardButton(text="💰 Деньги и долги", callback_data="tg:karma_pick:Деньги и долги")],
            [InlineKeyboardButton(text="🧭 Призвание души", callback_data="tg:karma_pick:Призвание души")],
            [InlineKeyboardButton(text="🕯 Род и корни", callback_data="tg:karma_pick:Род и корни")],
            [InlineKeyboardButton(text="⬅️ Назад к практикам", callback_data="tg:mystic")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🧬 <b>Кармический навигатор (900 ✨)</b>\n\n"
        "Какой жизненный узел ты хочешь распутать прямо сейчас?",
        reply_markup=kb,
        photo_path=resolve_asset_path("uslugi/Purple_demon_turns_cosmic_wheel_202607121938.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:karma_pick:"))
async def cb_karma_pick(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    choice = sanitize_user_input((callback.data or "").split(":", 2)[-1])[:60]
    allowed_karma = {"Любовь и союзы", "Деньги и долги", "Призвание души", "Род и корни"}
    if choice not in allowed_karma:
        choice = "Призвание души"
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="karma",
        title="🧬 Кармический навигатор",
        cost=900,
        partner_date=f"Запрос кармы: {choice}",
        message_id=callback.message.message_id,
        basis_lines=[f"Вектор: {choice}"],
    )


@router.callback_query(F.data == "tg:egyptian_oracle")
async def cb_egyptian_oracle(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="egyptian_oracle",
        title="🏺 Древний Египетский Оракул",
        cost=700,
        message_id=callback.message.message_id,
        basis_lines=["Книга Тота · 3 свитка богов Гелиополя"],
    )


@router.callback_query(F.data == "tg:shadow_oracle")
async def cb_shadow_oracle(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="shadow_oracle",
        title="👤 Теневой Оракул Лилит",
        cost=700,
        message_id=callback.message.message_id,
        basis_lines=["Теневые руны по Юнгу"],
    )


@router.callback_query(F.data == "tg:alchemist")
async def cb_alchemist(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="alchemist",
        title="🧪 Цифровой Алхимик",
        cost=700,
        message_id=callback.message.message_id,
        basis_lines=["Расчёт первоэлемента (Ртуть / Сера / Соль)"],
    )


@router.callback_query(F.data == "tg:chrono")
async def cb_chrono(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="chrono",
        title="⏱ Хроно-прогноз",
        cost=700,
        message_id=callback.message.message_id,
        basis_lines=["Личные ведьминские часы на 30 дней"],
    )


@router.callback_query(F.data == "tg:charoslov")
async def cb_charoslov(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="charoslov",
        title="🌾 Славянский Чарослов",
        cost=600,
        message_id=callback.message.message_id,
        basis_lines=["Обереги и ведовские практики дня"],
    )


@router.callback_query(F.data == "tg:antitaro")
async def cb_antitaro(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await _run_secret_art_section(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section="antitaro",
        title="🃏 Анти-Таро: Взгляд без иллюзий",
        cost=500,
        message_id=callback.message.message_id,
        basis_lines=["Трезвый разбор без розовых очков"],
    )
