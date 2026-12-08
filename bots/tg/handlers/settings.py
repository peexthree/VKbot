"""Хендлеры настроек Telegram-бота: данные рождения, утренний шёпот и история разборов."""

from datetime import datetime
import html
import json
import re
from typing import Optional

from aiogram import F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from bots.tg.keyboards import back_to_menu_kb
from bots.tg.ui import clear_last_bot_msg_id, ghost_edit, resolve_asset_path
from cache import (
    delete_temp_birth_data,
    get_fsm_state,
    platform_key,
    set_fsm_state,
    set_temp_birth_data,
)
from database import UserStorageError, get_user_by_tg, update_tg_user

router = Router(name="settings")

_FSM_STEP_EDIT_BIRTH = "tg_waiting_settings_birth"
_FSM_STEP_WAITING_EMAIL = "tg_waiting_email"
_BIRTH_INPUT_RE = re.compile(
    r"^\s*(\d{2}\.\d{2}\.\d{4})(?:\s+(\d{1,2}:\d{2}))?(?:\s+(.+?))?\s*$"
)
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
_CAPTION_MAX_LEN = 950


class _SettingsFsmFilter(BaseFilter):
    def __init__(self, step: str) -> None:
        self.step = step

    async def __call__(self, message: Message) -> bool:
        if not message.from_user or not message.text:
            return False
        if message.text.startswith("/"):
            return False
        raw = await get_fsm_state(platform_key("tg", message.from_user.id))
        if not raw:
            return False
        try:
            state = json.loads(raw)
            return state.get("step") == self.step
        except Exception:
            return raw == self.step


def _settings_kb(is_subscribed: bool) -> InlineKeyboardMarkup:
    whisper_label = "🔕 Утренний шёпот" if is_subscribed else "🔔 Утренний шёпот"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📝 Изменить данные рождения", callback_data="tg:edit_birth")],
            [InlineKeyboardButton(text=whisper_label, callback_data="tg:toggle_whisper")],
            [InlineKeyboardButton(text="📧 Привязать Email", callback_data="tg:bind_email")],
            [InlineKeyboardButton(text="🔄 Сбросить аккаунт", callback_data="tg:reset_account")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _back_to_settings_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад к настройкам", callback_data="tg:settings")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _reset_confirm_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⚠️ Подтвердить сброс", callback_data="tg:reset_confirm")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg:settings")],
        ]
    )


def _format_settings_text(user: dict, notice: str = "") -> str:
    birth_date = html.escape(str(user.get("birth_date") or "не указана"))
    birth_time = html.escape(str(user.get("birth_time") or "не указано"))
    birth_city = html.escape(str(user.get("birth_city") or "не указан"))
    email = html.escape(str(user.get("email") or "не привязан"))
    is_subscribed = user.get("is_subscribed") is not False
    whisper_status = "🔔 Включён" if is_subscribed else "🔕 Отключён"

    prefix = f"{notice}\n\n" if notice else ""
    return (
        f"{prefix}"
        f"⚙️ <b>Настройки профиля</b>\n\n"
        f"🎂 Дата рождения: <b>{birth_date}</b>\n"
        f"🕰 Время рождения: <b>{birth_time}</b>\n"
        f"🌆 Город рождения: <b>{birth_city}</b>\n"
        f"📧 Email: <b>{email}</b>\n"
        f"🌅 Утренний шёпот: <b>{whisper_status}</b>\n\n"
        f"Выбери, что хочешь изменить:"
    )


async def _show_settings(
    bot,
    chat_id: int,
    user: dict,
    *,
    message_id: Optional[int] = None,
    notice: str = "",
) -> None:
    is_subscribed = user.get("is_subscribed") is not False
    await ghost_edit(
        bot,
        chat_id,
        _format_settings_text(user, notice=notice),
        reply_markup=_settings_kb(is_subscribed),
        photo_path=resolve_asset_path("uslugi/settings.jpeg"),
        message_id=message_id,
    )


async def _clear_settings_fsm_if_active(tg_id: int) -> None:
    key = platform_key("tg", tg_id)
    raw = await get_fsm_state(key)
    if not raw:
        return
    our_steps = {_FSM_STEP_EDIT_BIRTH, _FSM_STEP_WAITING_EMAIL}
    try:
        state = json.loads(raw)
        is_ours = state.get("step") in our_steps
    except Exception:
        is_ours = raw in our_steps
    if is_ours:
        await set_fsm_state(key, "")


@router.callback_query(F.data == "tg:settings")
async def cb_settings(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    await _clear_settings_fsm_if_active(tg_id)

    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "Звёзды сегодня туманны, попробуй нажать /start.",
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    await _show_settings(
        callback.bot,
        callback.message.chat.id,
        user,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:toggle_whisper")
async def cb_toggle_whisper(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tg_id = callback.from_user.id
    try:
        user = await get_user_by_tg(tg_id, strict=True)
    except UserStorageError:
        await callback.answer("Звёзды сегодня туманны, попробуй через минуту.", show_alert=True)
        return
    if not user:
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    new_state = not (user.get("is_subscribed") is not False)
    updated = await update_tg_user(tg_id, {"is_subscribed": new_state})
    user = updated or {**user, "is_subscribed": new_state}

    await callback.answer("🔔 Утренний шёпот включён" if new_state else "🔕 Утренний шёпот отключён")
    await _show_settings(
        callback.bot,
        callback.message.chat.id,
        user,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:edit_birth")
async def cb_edit_birth(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _FSM_STEP_EDIT_BIRTH}),
    )

    text = (
        "📝 <b>Изменение данных рождения</b>\n\n"
        "Отправь в одном сообщении дату, время (по желанию) и город рождения:\n"
        "<code>ДД.ММ.ГГГГ ЧЧ:ММ Город</code>\n\n"
        "Например:\n"
        "• <code>15.04.1990 14:30 Москва</code>\n"
        "• <code>15.04.1990</code> (время установится как 12:00)"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_back_to_settings_kb(),
        photo_path=resolve_asset_path("uslugi/settings.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:bind_email")
async def cb_bind_email(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _FSM_STEP_WAITING_EMAIL}),
    )

    text = (
        "📧 <b>Привязка Email</b>\n\n"
        "Отправь свой адрес электронной почты (например, <code>name@example.com</code>):"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_back_to_settings_kb(),
        photo_path=resolve_asset_path("uslugi/settings.jpeg"),
        message_id=callback.message.message_id,
    )


@router.message(_SettingsFsmFilter(_FSM_STEP_WAITING_EMAIL), F.text)
async def msg_bind_email(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    tg_id = message.from_user.id
    email = message.text.strip()
    if not _EMAIL_RE.match(email):
        await ghost_edit(
            message.bot,
            message.chat.id,
            (
                "⚠️ Некорректный формат Email.\n"
                "Адрес должен содержать <code>@</code> и <code>.</code> "
                "(например, <code>name@example.com</code>). Попробуй ещё раз:"
            ),
            reply_markup=_back_to_settings_kb(),
        )
        return

    updates = {"email": email, "verification_status": "linked"}
    try:
        updated = await update_tg_user(tg_id, updates)
        await set_fsm_state(platform_key("tg", tg_id), "")
    except Exception as e:
        logger.error(f"Ошибка сохранения email для tg_id={tg_id}: {e}")
        await ghost_edit(
            message.bot,
            message.chat.id,
            "Звёзды сегодня туманны, попробуй через минуту.",
            reply_markup=_back_to_settings_kb(),
        )
        return

    user = updated or await get_user_by_tg(tg_id) or updates
    await _show_settings(
        message.bot,
        message.chat.id,
        user,
        notice=f"📧 <b>Email успешно привязан:</b> <code>{html.escape(email)}</code>",
    )


@router.callback_query(F.data == "tg:reset_account")
async def cb_reset_account(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    await _clear_settings_fsm_if_active(callback.from_user.id)
    text = (
        "🔄 <b>Сброс аккаунта</b>\n\n"
        "Ты уверен, что хочешь сбросить данные рождения и анкету? "
        "Баланс энергии сохранится, но регистрацию нужно будет пройти заново."
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_reset_confirm_kb(),
        photo_path=resolve_asset_path("uslugi/settings.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:reset_confirm")
async def cb_reset_confirm(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tg_id = callback.from_user.id
    updates = {
        "birth_date": "",
        "birth_time": "12:00",
        "birth_city": "",
        "core_profile": "",
        "is_registered": False,
    }
    try:
        await update_tg_user(tg_id, updates)
        await set_fsm_state(platform_key("tg", tg_id), "")
        await delete_temp_birth_data(platform_key("tg", tg_id))
        await clear_last_bot_msg_id(tg_id)
    except Exception as e:
        logger.error(f"Ошибка сброса аккаунта для tg_id={tg_id}: {e}")
        await callback.answer("Звёзды сегодня туманны, попробуй через минуту.", show_alert=True)
        return

    await callback.answer("🔄 Аккаунт сброшен")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        (
            "🔄 <b>Аккаунт сброшен</b>\n\n"
            "Данные рождения и профиль очищены. Нажми /start или вернись в главное меню, "
            "чтобы пройти регистрацию заново."
        ),
        reply_markup=back_to_menu_kb(),
        message_id=callback.message.message_id,
    )


def _parse_birth_input(raw_text: str) -> tuple[str, str, str]:
    match = _BIRTH_INPUT_RE.match(raw_text)
    if not match:
        raise ValueError("invalid format")

    date_str, time_part, city_part = match.group(1), match.group(2), match.group(3)
    parsed_dt = datetime.strptime(date_str, "%d.%m.%Y")
    if not (1900 <= parsed_dt.year <= datetime.now().year):
        raise ValueError("year out of range")

    if time_part:
        parsed_time = datetime.strptime(time_part, "%H:%M")
        time_str = parsed_time.strftime("%H:%M")
    else:
        time_str = "12:00"

    city_str = (city_part or "").strip()
    return date_str, time_str, city_str


@router.message(_SettingsFsmFilter(_FSM_STEP_EDIT_BIRTH), F.text)
async def msg_edit_birth(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    tg_id = message.from_user.id
    try:
        date_str, time_str, city_str = _parse_birth_input(message.text)
    except ValueError:
        await ghost_edit(
            message.bot,
            message.chat.id,
            (
                "⚠️ Не удалось распознать данные рождения.\n"
                "Отправь в формате <code>ДД.ММ.ГГГГ ЧЧ:ММ Город</code> или просто "
                "<code>ДД.ММ.ГГГГ</code> (например, <code>15.04.1990 14:30 Москва</code>):"
            ),
            reply_markup=_back_to_settings_kb(),
        )
        return

    core_profile = f"{date_str} {time_str} {city_str or 'Не указан'}"
    updates = {
        "birth_date": date_str,
        "birth_time": time_str,
        "birth_city": city_str,
        "core_profile": core_profile,
        "is_registered": True,
    }
    try:
        updated = await update_tg_user(tg_id, updates)
        await set_temp_birth_data(
            platform_key("tg", tg_id),
            {"date": date_str, "time": time_str, "city": city_str},
        )
        await set_fsm_state(platform_key("tg", tg_id), "")
    except Exception as e:
        logger.error(f"Ошибка сохранения данных рождения для tg_id={tg_id}: {e}")
        await ghost_edit(
            message.bot,
            message.chat.id,
            "Звёзды сегодня туманны, попробуй через минуту.",
            reply_markup=_back_to_settings_kb(),
        )
        return

    user = updated or await get_user_by_tg(tg_id) or updates
    await _show_settings(
        message.bot,
        message.chat.id,
        user,
        notice="✨ <b>Данные рождения обновлены!</b>",
    )


def _format_history_entry(idx: int, entry: object) -> str:
    if isinstance(entry, dict):
        title = entry.get("title") or entry.get("section") or entry.get("type") or "Расклад"
        date = entry.get("date") or entry.get("created_at") or ""
        body = entry.get("text") or entry.get("summary") or entry.get("reading") or ""
        header = f"<b>{idx}. {html.escape(str(title))}</b>"
        if date:
            header += f" <i>({html.escape(str(date))})</i>"
        raw_body = str(body or "").strip()
        if len(raw_body) > 150:
            raw_body = raw_body[:147].rstrip() + "..."
        snippet = html.escape(raw_body)
        return f"{header}\n{snippet}" if snippet else header

    raw_entry = str(entry).strip()
    if len(raw_entry) > 160:
        raw_entry = raw_entry[:157].rstrip() + "..."
    return f"<b>{idx}.</b> {html.escape(raw_entry)}"


@router.callback_query(F.data == "tg:history")
async def cb_history(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    user = await get_user_by_tg(callback.from_user.id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "Звёзды сегодня туманны, попробуй нажать /start.",
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    history = user.get("readings_history") or []
    if isinstance(history, list) and history:
        recent = list(reversed(history[-5:]))
        lines = [_format_history_entry(i, item) for i, item in enumerate(recent, start=1)]
        text = "📜 <b>История твоих разборов</b>\n\n" + "\n\n".join(lines)
    else:
        latest = (user.get("latest_reading_text") or "").strip()
        if latest:
            if len(latest) > 800:
                latest = latest[:797].rstrip() + "..."
            safe_latest = html.escape(latest)
            text = f"📜 <b>Последний разбор</b>\n\n{safe_latest}"
        else:
            text = (
                "📜 <b>История разборов</b>\n\n"
                "Здесь пока пусто. Сделай первый расклад Таро или открой Карту дня ✨"
            )

    history_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ В Гримуар", callback_data="tg:grimoire")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )
    photo_path = resolve_asset_path("uslugi/history.jpeg") if len(text) <= _CAPTION_MAX_LEN else None
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=history_kb,
        photo_path=photo_path,
        message_id=callback.message.message_id,
    )
