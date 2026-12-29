"""Пошаговый онбординг нового пользователя Telegram-бота (как в VK)."""

import datetime
import html
import json
import re
from typing import Optional

from aiogram import F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from ai.logic import generate_text
from bots.tg.keyboards import get_tg_channel_url, main_menu_kb
from bots.tg.profile_utils import calculate_rank, get_lunar_phase_info, get_seasonal_line, get_skin_status_phrase
from bots.tg.ui import ghost_edit, resolve_asset_path
from cache import get_fsm_state, platform_key, set_fsm_state, set_temp_birth_data
from database import get_user_by_tg, update_tg_user

router = Router(name="onboarding")

_DATE_RE = re.compile(r"^\s*(\d{2})\.(\d{2})\.(\d{4})\s*$")
_TIME_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})\s*$")


class _OnboardingStepFilter(BaseFilter):
    def __init__(self, expected_step: str):
        self.expected_step = expected_step

    async def __call__(self, message: Message) -> bool:
        if not message.from_user or not message.text:
            return False
        raw = await get_fsm_state(platform_key("tg", message.from_user.id))
        if not raw:
            return False
        try:
            state = json.loads(raw)
            return state.get("step") == self.expected_step
        except Exception:
            return False


def _choose_skin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🃏 Вытянуть бесплатную Карту дня", callback_data="tg_ob:quick_card")],
            [InlineKeyboardButton(text="🌸 Олеся — мягко и бережно", callback_data="tg_ob:skin:olesya")],
            [InlineKeyboardButton(text="🕯 Александр — глубоко и прямо", callback_data="tg_ob:skin:sheps_alex")],
            [InlineKeyboardButton(text="🧠 Вольф Мессинг — чётко и по делу", callback_data="tg_ob:skin:messing")],
            [InlineKeyboardButton(text="⏭ Пропустить в меню", callback_data="tg_ob:skip")],
        ]
    )


_FREE_SKINS = {"olesya", "sheps_alex", "messing"}


def _safe_load_fsm_dict(raw: Optional[str]) -> dict:
    if not raw:
        return {}
    try:
        parsed = json.loads(raw)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


async def start_onboarding(bot, chat_id: int, tg_id: int, first_name: str = "", notice: str = "") -> None:
    """Запускает шаг 1 онбординга: выбор проводника."""
    await set_fsm_state(platform_key("tg", tg_id), json.dumps({"step": "tg_ob_skin"}))
    name = html.escape(first_name or "Путник")
    prefix = f"{notice}\n\n" if notice else ""
    await ghost_edit(
        bot,
        chat_id,
        f"{prefix}🌙 <b>Добро пожаловать в АНТИ-ТАР, {name}!</b>\n\n"
        f"Здесь можно получить расклад Таро, бесплатную Карту дня или спокойный разбор важной жизненной ситуации.\n\n"
        f"Начни с бесплатной <b>🃏 Карты дня</b> в один клик — или сразу выбери наставника ниже (его можно сменить в любой момент):",
        reply_markup=_choose_skin_kb(),
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
    )


@router.callback_query(F.data == "tg_ob:quick_card")
async def cb_ob_quick_card(callback: CallbackQuery) -> None:
    """Мгновенный старт: ставим Олесю по умолчанию, выдаём приветственные +350 ✨ и открываем Карту дня."""
    if not callback.from_user or not callback.message or not callback.bot:
        return
    tg_id = callback.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")
    existing = await get_user_by_tg(tg_id) or {}
    updates: dict = {"active_skin": existing.get("active_skin") or "olesya", "is_registered": True}
    if not existing.get("welcome_bonus_received"):
        updates["balance"] = int(existing.get("balance") or 0) + 350
        updates["welcome_bonus_received"] = True
    await update_tg_user(tg_id, updates)

    from bots.tg.handlers.card_of_day import cb_card_of_day_draw

    await cb_card_of_day_draw(callback)


@router.callback_query(F.data == "tg_ob:skip")
async def cb_ob_skip(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    tg_id = callback.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")
    existing = await get_user_by_tg(tg_id) or {}
    updates: dict = {"is_registered": True}
    if not existing.get("welcome_bonus_received"):
        updates["balance"] = int(existing.get("balance") or 0) + 350
        updates["welcome_bonus_received"] = True
    updated = await update_tg_user(tg_id, updates)
    user = updated if isinstance(updated, dict) else existing
    name = html.escape(user.get("first_name") or "Путник")
    balance = int(user.get("balance") or 0)
    streak = int(user.get("visit_streak") or 0)
    level, rank = calculate_rank(user)
    lunar_name, _ = get_lunar_phase_info()
    seasonal = get_seasonal_line()
    seasonal_block = f"\n{seasonal}" if seasonal else ""
    status_phrase = html.escape(get_skin_status_phrase(user.get("active_skin") or "olesya"))

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🌙 <b>АНТИ-ТАР — Пространство Оракула</b>\n\n"
        f"👤 <b>{name}</b> · <i>{rank} (Ур. {level})</i>\n"
        f"⚡ Энергия: <b>{balance} ✨</b>  |  🔥 Стрик: <b>{streak} дн.</b>\n"
        f"{lunar_name}{seasonal_block}\n\n"
        f"💬 <i>«{status_phrase}»</i>\n\n"
        f"Выбери действие ниже:",
        reply_markup=main_menu_kb(is_vk_linked=bool(user.get("vk_id"))),
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg_ob:skin:"))
async def cb_ob_skin(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    skin = (callback.data or "").split(":")[-1]
    if skin not in _FREE_SKINS:
        skin = "olesya"
    tg_id = callback.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")
    existing = await get_user_by_tg(tg_id) or {}
    updates: dict = {"active_skin": skin, "is_registered": True}
    welcome_given = False
    if not existing.get("welcome_bonus_received"):
        updates["balance"] = int(existing.get("balance") or 0) + 350
        updates["welcome_bonus_received"] = True
        welcome_given = True
    updated = await update_tg_user(tg_id, updates)
    user = updated if isinstance(updated, dict) else existing
    name = html.escape(user.get("first_name") or "Путник")
    balance = int(user.get("balance") or 0)
    status_phrase = html.escape(get_skin_status_phrase(skin))
    channel_url = html.escape(get_tg_channel_url())
    gift_line = (
        f"🎁 <b>Подарок за знакомство: +350 ✨</b> (у тебя <b>{balance} ✨</b> — хватит на первый полноценный расклад Таро!)\n\n"
        if welcome_given
        else f"⚡ Твой баланс: <b>{balance} ✨</b>\n\n"
    )
    first_step_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🃏 Бесплатная Карта дня", callback_data="tg:card_of_day")],
            [InlineKeyboardButton(text="🔮 Попробовать первый расклад Таро", callback_data="tg:tarot_menu")],
            [InlineKeyboardButton(text="🏠 Открыть всё меню", callback_data="tg:menu")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"✨ <b>Готово, {name}! Наставник выбран.</b>\n\n"
        f"💬 <i>«{status_phrase}»</i>\n\n"
        f"{gift_line}"
        f"С чего начнём прямо сейчас?\n\n"
        f"📢 <a href=\"{channel_url}\">Наш Telegram-канал</a> — прогнозы дня и промокоды.",
        reply_markup=first_step_kb,
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.message(_OnboardingStepFilter("tg_ob_date"))
async def msg_ob_date(message: Message) -> None:
    if not message.from_user or not message.text or not message.bot:
        return
    tg_id = message.from_user.id
    match = _DATE_RE.match(message.text)
    if not match:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Не распознала формат. Напиши дату как <code>15.04.1990</code>:",
        )
        return

    date_str = f"{match.group(1)}.{match.group(2)}.{match.group(3)}"
    try:
        dt = datetime.datetime.strptime(date_str, "%d.%m.%Y")
        if not (1920 <= dt.year <= datetime.datetime.now().year):
            raise ValueError("range")
    except ValueError:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Проверь дату рождения — она должна быть реальной (например, <code>15.04.1990</code>):",
        )
        return

    raw = await get_fsm_state(platform_key("tg", tg_id))
    state = _safe_load_fsm_dict(raw)
    state["step"] = "tg_ob_time"
    state["date"] = date_str
    await set_fsm_state(platform_key("tg", tg_id), json.dumps(state))

    await ghost_edit(
        message.bot,
        message.chat.id,
        "🕐 <b>Шаг 3 из 4: Время рождения</b>\n\n"
        "Напиши время рождения (например, <code>14:30</code>) или нажми кнопку ниже:",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="🕐 Не знаю (12:00)", callback_data="tg_ob:time_default")]]
        ),
    )


@router.callback_query(F.data == "tg_ob:time_default")
async def cb_ob_time_default(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    tg_id = callback.from_user.id
    raw = await get_fsm_state(platform_key("tg", tg_id))
    state = _safe_load_fsm_dict(raw)
    state["step"] = "tg_ob_city"
    state["time"] = "12:00"
    await set_fsm_state(platform_key("tg", tg_id), json.dumps(state))

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🌍 <b>Шаг 4 из 4: Город рождения</b>\n\n"
        "Напиши город рождения (например, <code>Москва</code>):",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⏭ Пропустить город", callback_data="tg_ob:city_skip")]]
        ),
        message_id=callback.message.message_id,
    )


@router.message(_OnboardingStepFilter("tg_ob_time"))
async def msg_ob_time(message: Message) -> None:
    if not message.from_user or not message.text or not message.bot:
        return
    tg_id = message.from_user.id
    match = _TIME_RE.match(message.text)
    if not match:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Укажи время в формате <code>14:30</code>:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[[InlineKeyboardButton(text="🕐 Не знаю (12:00)", callback_data="tg_ob:time_default")]]
            ),
        )
        return

    hh, mm = int(match.group(1)), int(match.group(2))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        await ghost_edit(message.bot, message.chat.id, "⚠️ Проверь часы и минуты (например, <code>09:45</code>):")
        return

    raw = await get_fsm_state(platform_key("tg", tg_id))
    state = _safe_load_fsm_dict(raw)
    state["step"] = "tg_ob_city"
    state["time"] = f"{hh:02d}:{mm:02d}"
    await set_fsm_state(platform_key("tg", tg_id), json.dumps(state))

    await ghost_edit(
        message.bot,
        message.chat.id,
        "🌍 <b>Шаг 4 из 4: Город рождения</b>\n\n"
        "Напиши город рождения (например, <code>Москва</code>):",
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="⏭ Пропустить город", callback_data="tg_ob:city_skip")]]
        ),
    )


async def _finish_onboarding(
    bot,
    chat_id: int,
    tg_id: int,
    state: dict,
    city: str,
    message_id: Optional[int] = None,
) -> None:
    date_str = state.get("date") or "01.01.1995"
    time_str = state.get("time") or "12:00"
    skin = state.get("skin") or "olesya"

    core_profile = f"{date_str} {time_str} {city or 'Не указан'}"
    await set_fsm_state(platform_key("tg", tg_id), "")
    await set_temp_birth_data(platform_key("tg", tg_id), {"date": date_str, "time": time_str, "city": city})

    user = await update_tg_user(
        tg_id,
        {
            "birth_date": date_str,
            "birth_time": time_str,
            "birth_city": city,
            "core_profile": core_profile,
            "is_registered": True,
            "free_teaser_used": True,
        },
    ) or await get_user_by_tg(tg_id) or {}

    teaser = None
    try:
        teaser = await generate_text(
            prompt=(
                f"Сделай короткий, яркий и тёплый стартовый астрологический тизер-портрет (до 550 символов) "
                f"для пользователя с датой рождения {date_str} ({time_str}, {city or 'город не указан'}). "
                f"Подсвети 1 сильную сторону и 1 точку роста."
            ),
            skin=skin,
        )
    except Exception as e:
        logger.warning(f"Onboarding teaser failed for tg_id={tg_id}: {e}")

    teaser_block = (
        f"\n\n✨ <b>Твой стартовый инсайт:</b>\n{html.escape(teaser.strip())}"
        if teaser and teaser not in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE")
        else ""
    )
    channel_url = html.escape(get_tg_channel_url())
    await ghost_edit(
        bot,
        chat_id,
        f"🎉 <b>Настройка завершена!</b>\n"
        f"📍 {html.escape(core_profile)}{teaser_block}\n\n"
        f"📢 <a href=\"{channel_url}\">Наш Telegram-канал</a> — прогнозы дня и тайные промокоды.",
        reply_markup=main_menu_kb(is_vk_linked=bool(user.get("vk_id"))),
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=message_id,
    )


@router.callback_query(F.data == "tg_ob:city_skip")
async def cb_ob_city_skip(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    tg_id = callback.from_user.id
    raw = await get_fsm_state(platform_key("tg", tg_id))
    state = _safe_load_fsm_dict(raw)
    await _finish_onboarding(
        callback.bot,
        callback.message.chat.id,
        tg_id,
        state,
        city="",
        message_id=callback.message.message_id,
    )


@router.message(_OnboardingStepFilter("tg_ob_city"))
async def msg_ob_city(message: Message) -> None:
    if not message.from_user or not message.text or not message.bot:
        return
    tg_id = message.from_user.id
    raw = await get_fsm_state(platform_key("tg", tg_id))
    state = _safe_load_fsm_dict(raw)
    city = message.text.strip()[:80]
    await _finish_onboarding(message.bot, message.chat.id, tg_id, state, city=city)
