"""Админ-панель и команды Telegram-бота (/admin, /give)."""

import asyncio
import datetime
import html
import json
import os
from typing import Optional

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.filters import BaseFilter, Command, CommandObject
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from bots.tg.autoposter import post_to_tg_channel, publish_custom_to_tg_channel
from bots.tg.ui import ghost_edit
from cache import get_fsm_state, platform_key, set_fsm_state
from database import (
    add_energy_by_account,
    get_all_users,
    get_last_feedbacks,
    get_unposted_feedbacks,
    get_user,
    get_user_by_tg,
    get_user_count,
    mark_feedbacks_as_posted,
    update_user_by_account_id,
)

router = Router(name="admin")

_STEP_SEARCH = "tg_adm_search"
_STEP_BROADCAST = "tg_adm_broadcast"
_STEP_BROADCAST_CONFIRM = "tg_adm_broadcast_confirm"
_STEP_MASS_ENERGY = "tg_adm_mass_energy"
_STEP_MASS_ENERGY_CONFIRM = "tg_adm_mass_energy_confirm"
_STEP_FB_VIEW = "tg_adm_fb_view"
_STEP_REPLY = "tg_adm_reply"
_STEP_CHANNEL_POST = "tg_adm_channel_post"
_STEP_CHANNEL_POST_CONFIRM = "tg_adm_channel_post_confirm"


def _is_admin(tg_id: int) -> bool:
    raw = os.getenv("TG_ADMIN_ID") or os.getenv("ADMIN_ID") or ""
    admin_ids = {item.strip() for item in raw.split(",") if item.strip()}
    return str(tg_id) in admin_ids


async def _get_admin_fsm(tg_id: int) -> dict:
    raw = await get_fsm_state(platform_key("tg", tg_id))
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


async def _clear_admin_fsm(tg_id: int) -> None:
    await set_fsm_state(platform_key("tg", tg_id), "")


class _AdminFsmFilter(BaseFilter):
    """Фильтр Redis FSM для шагов админ-панели."""

    def __init__(self, step: str, allow_media: bool = False) -> None:
        self.step = step
        self.allow_media = allow_media

    async def __call__(self, message: Message) -> bool:
        if not message.from_user:
            return False
        if self.allow_media:
            if not (message.text or message.photo):
                return False
        elif not message.text:
            return False
        if message.text and message.text.startswith("/"):
            return False
        if not _is_admin(message.from_user.id):
            return False
        state = await _get_admin_fsm(message.from_user.id)
        return state.get("step") == self.step


def _parse_vip_expiry(user: Optional[dict]) -> Optional[datetime.datetime]:
    if not user:
        return None
    raw = user.get("vip_unlimited_expires_at")
    if not raw:
        return None
    try:
        if isinstance(raw, datetime.datetime):
            expires_at = raw
        else:
            expires_at = datetime.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=datetime.timezone.utc)
        return expires_at
    except Exception:
        return None


def _home_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Аналитика", callback_data="tg_adm:stats"),
                InlineKeyboardButton(text="🔍 Найти юзера", callback_data="tg_adm:search"),
            ],
            [
                InlineKeyboardButton(text="📢 Рассылка", callback_data="tg_adm:broadcast"),
                InlineKeyboardButton(text="📣 Автопост в канал", callback_data="tg_adm:autopost"),
            ],
            [
                InlineKeyboardButton(text="✍️ Свой пост в канал", callback_data="tg_adm:channel_post"),
            ],
            [
                InlineKeyboardButton(text="🎁 Массовая энергия", callback_data="tg_adm:mass_energy"),
                InlineKeyboardButton(text="⭐ Отзывы", callback_data="tg_adm:feedbacks"),
            ],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _back_home_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ В админ-панель", callback_data="tg_adm:home")]
        ]
    )


def _cancel_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg_adm:home")]
        ]
    )


def _user_target_token(user: dict) -> str:
    if user.get("tg_id"):
        return str(int(user["tg_id"]))
    return f"vk_{int(user['vk_id'])}"


async def _resolve_user_by_token(token: str) -> Optional[dict]:
    if token.startswith("vk_"):
        raw = token.removeprefix("vk_")
        if raw.lstrip("-").isdigit():
            return await get_user(int(raw))
        return None
    if token.lstrip("-").isdigit():
        return await get_user_by_tg(int(token))
    return None


def _user_card_kb(user: dict) -> InlineKeyboardMarkup:
    token = _user_target_token(user)
    rows = [
        [InlineKeyboardButton(text="⚡ +1000 ✨", callback_data=f"tg_adm:give1k:{token}")],
        [InlineKeyboardButton(text="👑 Выдать VIP 30д", callback_data=f"tg_adm:vip30:{token}")],
        [InlineKeyboardButton(text="🔄 Сбросить КД Карты дня", callback_data=f"tg_adm:reset_cod:{token}")],
    ]
    if user.get("tg_id"):
        rows.append([InlineKeyboardButton(text="💬 Ответить", callback_data=f"tg_adm:reply:{int(user['tg_id'])}")])
    rows.append(
        [
            InlineKeyboardButton(text="🔍 Другой юзер", callback_data="tg_adm:search"),
            InlineKeyboardButton(text="⬅️ Назад", callback_data="tg_adm:home"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _format_user_card(user: dict, notice: str = "") -> str:
    name = html.escape(str(user.get("first_name") or "Без имени"))
    tg_id = user.get("tg_id") or "—"
    vk_id = user.get("vk_id") or "—"
    username = f"@{html.escape(str(user['tg_username']))}" if user.get("tg_username") else "—"
    balance = int(user.get("balance") or 0)
    registered = "✅ Да" if user.get("is_registered") else "❌ Нет"

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    vip_exp = _parse_vip_expiry(user)
    if vip_exp and vip_exp > now_utc:
        vip_status = f"👑 Активен до {vip_exp.strftime('%d.%m.%Y %H:%M')} UTC"
    else:
        vip_status = "⚪ Не активен"

    purchased = user.get("purchased_sections") or {}
    cod_last = purchased.get("card_of_day_last_used") if isinstance(purchased, dict) else None
    cod_status = html.escape(str(cod_last)[:19].replace("T", " ")) if cod_last else "Готова"

    prefix = f"{notice}\n\n" if notice else ""
    return (
        f"{prefix}"
        f"👤 <b>Карточка пользователя</b>\n\n"
        f"• Имя: <b>{name}</b> ({username})\n"
        f"• TG ID: <code>{tg_id}</code>\n"
        f"• VK ID: <code>{vk_id}</code>\n"
        f"• Регистрация: {registered}\n"
        f"• Баланс: <b>{balance} ✨</b>\n"
        f"• VIP: {vip_status}\n"
        f"• Карта дня КД: <code>{cod_status}</code>"
    )


async def _render_home(bot, chat_id: int, message_id: Optional[int] = None) -> None:
    total_users = await get_user_count()
    text = (
        f"🛠 <b>Админ-панель Telegram-бота</b>\n\n"
        f"👥 Всего пользователей в базе: <b>{total_users}</b>\n\n"
        f"Команда быстрого начисления:\n"
        f"• <code>/give &lt;tg_id&gt; &lt;amount&gt;</code>\n\n"
        f"Выбери действие:"
    )
    await ghost_edit(
        bot,
        chat_id,
        text,
        reply_markup=_home_kb(),
        message_id=message_id,
    )


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not message.from_user or not message.bot or not _is_admin(message.from_user.id):
        return
    await _clear_admin_fsm(message.from_user.id)
    await _render_home(message.bot, message.chat.id)


@router.callback_query(F.data == "tg_adm:home")
async def cb_admin_home(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return
    await _clear_admin_fsm(callback.from_user.id)
    await _render_home(callback.bot, callback.message.chat.id, message_id=callback.message.message_id)
    await callback.answer()


@router.callback_query(F.data == "tg_adm:stats")
async def cb_admin_stats(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await callback.answer("⏳ Собираю аналитику...")
    users = await get_all_users()
    now_utc = datetime.datetime.now(datetime.timezone.utc)

    total = len(users)
    tg_count = sum(1 for u in users if u.get("tg_id"))
    vk_linked = sum(1 for u in users if u.get("vk_id") and u.get("tg_id"))
    vip_active = sum(
        1 for u in users
        if (exp := _parse_vip_expiry(u)) is not None and exp > now_utc
    )
    registered = sum(1 for u in users if u.get("is_registered"))
    total_balance = sum(int(u.get("balance") or 0) for u in users)

    text = (
        "📊 <b>Аналитика АНТИ-ТАР</b>\n\n"
        f"• Всего пользователей: <b>{total}</b>\n"
        f"• С Telegram (<code>tg_id</code>): <b>{tg_count}</b>\n"
        f"• Связка VK + TG: <b>{vk_linked}</b>\n"
        f"• Активный VIP: <b>{vip_active}</b>\n"
        f"• Зарегистрированы: <b>{registered}</b>\n"
        f"• Общий баланс энергии: <b>{total_balance:,} ✨</b>".replace(",", " ")
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_adm:stats")],
            [InlineKeyboardButton(text="⬅️ В админ-панель", callback_data="tg_adm:home")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:search")
async def cb_admin_search(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_SEARCH}),
        ttl=600,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🔍 <b>Поиск пользователя</b>\n\nОтправь числовой <code>tg_id</code> или <code>vk_id</code> пользователя:",
        reply_markup=_cancel_kb(),
        message_id=callback.message.message_id,
    )
    await callback.answer()


@router.message(_AdminFsmFilter(_STEP_SEARCH))
async def msg_admin_search(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    raw = message.text.strip()
    if not raw.isdigit():
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Ожидается числовой ID (<code>tg_id</code> или <code>vk_id</code>). Попробуй ещё раз:",
            reply_markup=_cancel_kb(),
        )
        return

    target_id = int(raw)
    user = await get_user_by_tg(target_id)
    if not user:
        user = await get_user(target_id)

    await _clear_admin_fsm(message.from_user.id)

    if not user:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔍 Искать снова", callback_data="tg_adm:search")],
                [InlineKeyboardButton(text="⬅️ В админ-панель", callback_data="tg_adm:home")],
            ]
        )
        await ghost_edit(
            message.bot,
            message.chat.id,
            f"⚠️ Пользователь с ID <code>{target_id}</code> не найден.",
            reply_markup=kb,
        )
        return

    await ghost_edit(
        message.bot,
        message.chat.id,
        _format_user_card(user),
        reply_markup=_user_card_kb(user),
    )


@router.callback_query(F.data.startswith("tg_adm:give1k:"))
async def cb_admin_give1k(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    token = callback.data.removeprefix("tg_adm:give1k:")
    user = await _resolve_user_by_token(token)
    if not user or not user.get("account_id"):
        await callback.answer("⚠️ Пользователь не найден.", show_alert=True)
        return

    ok = await add_energy_by_account(str(user["account_id"]), 1000)
    if not ok:
        await callback.answer("❌ Не удалось начислить энергию.", show_alert=True)
        return

    logger.info(f"TG Admin {callback.from_user.id} gave +1000 energy to token={token}")
    updated = await _resolve_user_by_token(token) or user
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        _format_user_card(updated, notice="✅ Начислено <b>+1000 ✨</b>"),
        reply_markup=_user_card_kb(updated),
        message_id=callback.message.message_id,
    )
    await callback.answer("✅ +1000 ✨ начислено")


@router.callback_query(F.data.startswith("tg_adm:vip30:"))
async def cb_admin_vip30(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    token = callback.data.removeprefix("tg_adm:vip30:")
    user = await _resolve_user_by_token(token)
    if not user or not user.get("account_id"):
        await callback.answer("⚠️ Пользователь не найден.", show_alert=True)
        return

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    current_exp = _parse_vip_expiry(user)
    base = current_exp if (current_exp and current_exp > now_utc) else now_utc
    new_exp = base + datetime.timedelta(days=30)

    updated = await update_user_by_account_id(
        str(user["account_id"]),
        {"vip_unlimited_expires_at": new_exp.isoformat()},
    )
    if not updated:
        await callback.answer("❌ Не удалось выдать VIP.", show_alert=True)
        return

    logger.info(f"TG Admin {callback.from_user.id} granted VIP 30d to token={token}")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        _format_user_card(updated, notice="👑 Выдан <b>VIP на 30 дней</b>"),
        reply_markup=_user_card_kb(updated),
        message_id=callback.message.message_id,
    )
    await callback.answer("👑 VIP на 30 дней выдан")


@router.callback_query(F.data.startswith("tg_adm:reset_cod:"))
async def cb_admin_reset_cod(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    token = callback.data.removeprefix("tg_adm:reset_cod:")
    user = await _resolve_user_by_token(token)
    if not user or not user.get("account_id"):
        await callback.answer("⚠️ Пользователь не найден.", show_alert=True)
        return

    purchased = dict(user.get("purchased_sections") or {})
    purchased.pop("card_of_day_last_used", None)

    updated = await update_user_by_account_id(
        str(user["account_id"]),
        {"purchased_sections": purchased},
    )
    if not updated:
        await callback.answer("❌ Не удалось сбросить КД.", show_alert=True)
        return

    logger.info(f"TG Admin {callback.from_user.id} reset Card of Day CD for token={token}")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        _format_user_card(updated, notice="🔄 Кулдаун <b>Карты дня</b> сброшен"),
        reply_markup=_user_card_kb(updated),
        message_id=callback.message.message_id,
    )
    await callback.answer("🔄 КД Карты дня сброшен")


@router.callback_query(F.data == "tg_adm:broadcast")
async def cb_admin_broadcast(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_BROADCAST}),
        ttl=600,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "📢 <b>Рассылка по Telegram-пользователям</b>\n\nОтправь текст сообщения для рассылки:",
        reply_markup=_cancel_kb(),
        message_id=callback.message.message_id,
    )
    await callback.answer()


@router.message(_AdminFsmFilter(_STEP_BROADCAST))
async def msg_admin_broadcast_draft(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    draft = message.text
    await set_fsm_state(
        platform_key("tg", message.from_user.id),
        json.dumps({"step": _STEP_BROADCAST_CONFIRM, "draft": draft}),
        ttl=600,
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить рассылку", callback_data="tg_adm:broadcast_go")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg_adm:home")],
        ]
    )
    await ghost_edit(
        message.bot,
        message.chat.id,
        f"📢 <b>Предпросмотр рассылки</b>\n\n{html.escape(draft)}\n\nОтправить всем пользователям Telegram?",
        reply_markup=kb,
    )


@router.callback_query(F.data == "tg_adm:broadcast_go")
async def cb_admin_broadcast_go(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    state = await _get_admin_fsm(callback.from_user.id)
    draft = state.get("draft") if state.get("step") == _STEP_BROADCAST_CONFIRM else None
    await _clear_admin_fsm(callback.from_user.id)

    if not draft:
        await callback.answer("⚠️ Черновик рассылки не найден или устарел.", show_alert=True)
        await _render_home(callback.bot, callback.message.chat.id, message_id=callback.message.message_id)
        return

    await callback.answer("⏳ Запускаю рассылку...")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "⏳ <b>Рассылка запущена...</b>\nПожалуйста, подожди.",
        message_id=callback.message.message_id,
    )

    users = await get_all_users()
    tg_ids = list({int(u["tg_id"]) for u in users if u.get("tg_id")})

    sent = 0
    failed = 0
    for uid in tg_ids:
        try:
            await callback.bot.send_message(chat_id=uid, text=draft, parse_mode=None)
            sent += 1
        except Exception as e:
            failed += 1
            logger.debug(f"Broadcast send failed for tg_id={uid}: {e}")
        await asyncio.sleep(0.05)

    logger.info(f"TG Admin {callback.from_user.id} broadcast done: sent={sent}, failed={failed}")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        (
            "📢 <b>Рассылка завершена</b>\n\n"
            f"✅ Доставлено: <b>{sent}</b>\n"
            f"❌ Ошибок: <b>{failed}</b>"
        ),
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:autopost")
async def cb_admin_autopost(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    if not os.getenv("TG_CHANNEL_ID", "").strip():
        await callback.answer("⚠️ TG_CHANNEL_ID не задан.", show_alert=True)
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ <b>Пост в TG-канал</b>\n\nПеременная окружения <code>TG_CHANNEL_ID</code> не задана.",
            reply_markup=_back_home_kb(),
            message_id=callback.message.message_id,
        )
        return

    await callback.answer("⏳ Генерирую и публикую пост...")
    ok = await post_to_tg_channel(callback.bot)
    if ok:
        text = "✅ <b>Пост успешно опубликован в Telegram-канал!</b>"
    else:
        text = "❌ <b>Не удалось опубликовать пост.</b> Проверь логи и права бота в канале."

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:channel_post")
async def cb_admin_channel_post(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    if not os.getenv("TG_CHANNEL_ID", "").strip():
        await callback.answer("⚠️ TG_CHANNEL_ID не задан.", show_alert=True)
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ <b>Свой пост в TG-канал</b>\n\nПеременная окружения <code>TG_CHANNEL_ID</code> не задана.",
            reply_markup=_back_home_kb(),
            message_id=callback.message.message_id,
        )
        return

    await callback.answer()
    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_CHANNEL_POST}),
        ttl=600,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        (
            "✍️ <b>Свой пост в Telegram-канал</b>\n\n"
            "Отправь текст поста (или фото с подписью) следующим сообщением.\n"
            "Бот опубликует его в канал от лица канала и автоматически добавит кнопку <b>🔮 Открыть Оракула</b>."
        ),
        reply_markup=_cancel_kb(),
        message_id=callback.message.message_id,
    )


@router.message(_AdminFsmFilter(_STEP_CHANNEL_POST, allow_media=True))
async def msg_admin_channel_post(message: Message) -> None:
    if not message.from_user or not message.bot:
        return

    html_body = (message.html_text or "").strip()
    photo_file_id = message.photo[-1].file_id if message.photo else None

    if not html_body and not photo_file_id:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Отправь текст или фото с подписью:",
            reply_markup=_cancel_kb(),
        )
        return

    if photo_file_id and len(html_body) > 1024:
        await ghost_edit(
            message.bot,
            message.chat.id,
            f"⚠️ Подпись к фото слишком длинная ({len(html_body)}/1024 символов). Сократи текст и отправь снова:",
            reply_markup=_cancel_kb(),
        )
        return

    await set_fsm_state(
        platform_key("tg", message.from_user.id),
        json.dumps(
            {
                "step": _STEP_CHANNEL_POST_CONFIRM,
                "html_text": html_body,
                "photo_file_id": photo_file_id,
            }
        ),
        ttl=600,
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Опубликовать в канал", callback_data="tg_adm:channel_post_go")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg_adm:home")],
        ]
    )
    media_label = "Фото + подпись" if photo_file_id else "Текст"
    preview = html_body[:350] + ("..." if len(html_body) > 350 else "")
    await ghost_edit(
        message.bot,
        message.chat.id,
        (
            f"✍️ <b>Подтверждение поста в канал</b> ({media_label})\n\n"
            f"{preview or '<i>без подписи</i>'}"
        ),
        reply_markup=kb,
    )


@router.callback_query(F.data == "tg_adm:channel_post_go")
async def cb_admin_channel_post_go(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    state = await _get_admin_fsm(callback.from_user.id)
    if state.get("step") != _STEP_CHANNEL_POST_CONFIRM:
        await callback.answer("⚠️ Черновик поста устарел.", show_alert=True)
        await _render_home(callback.bot, callback.message.chat.id, message_id=callback.message.message_id)
        return

    html_body = str(state.get("html_text") or "")
    photo_file_id = state.get("photo_file_id")
    await _clear_admin_fsm(callback.from_user.id)

    await callback.answer("⏳ Публикую в канал...")
    ok = await publish_custom_to_tg_channel(
        callback.bot,
        text=html_body,
        photo_file_id=str(photo_file_id) if photo_file_id else None,
        parse_mode=ParseMode.HTML,
    )
    if ok:
        text = "✅ <b>Свой пост опубликован в Telegram-канал!</b>"
    else:
        text = "❌ <b>Не удалось опубликовать пост.</b> Проверь <code>TG_CHANNEL_ID</code> и права бота в канале."

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:mass_energy")
async def cb_admin_mass_energy(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_MASS_ENERGY}),
        ttl=600,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🎁 <b>Массовое начисление энергии</b>\n\nОтправь целое число энергии (✨), которое начислить всем Telegram-пользователям:",
        reply_markup=_cancel_kb(),
        message_id=callback.message.message_id,
    )
    await callback.answer()


@router.message(_AdminFsmFilter(_STEP_MASS_ENERGY))
async def msg_admin_mass_energy_amount(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    raw = message.text.strip()
    try:
        amount = int(raw)
    except ValueError:
        amount = 0

    if amount <= 0:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Ожидается положительное целое число (например, <code>100</code>). Попробуй ещё раз:",
            reply_markup=_cancel_kb(),
        )
        return

    await set_fsm_state(
        platform_key("tg", message.from_user.id),
        json.dumps({"step": _STEP_MASS_ENERGY_CONFIRM, "amount": amount}),
        ttl=600,
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"✅ Начислить +{amount} ✨ всем", callback_data="tg_adm:mass_energy_go")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg_adm:home")],
        ]
    )
    await ghost_edit(
        message.bot,
        message.chat.id,
        f"🎁 <b>Подтверждение массового начисления</b>\n\nНачислить <b>+{amount} ✨</b> всем пользователям Telegram?",
        reply_markup=kb,
    )


@router.callback_query(F.data == "tg_adm:mass_energy_go")
async def cb_admin_mass_energy_go(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    state = await _get_admin_fsm(callback.from_user.id)
    amount = state.get("amount") if state.get("step") == _STEP_MASS_ENERGY_CONFIRM else None
    await _clear_admin_fsm(callback.from_user.id)

    if not isinstance(amount, int) or amount <= 0:
        await callback.answer("⚠️ Запрос устарел или некорректен.", show_alert=True)
        await _render_home(callback.bot, callback.message.chat.id, message_id=callback.message.message_id)
        return

    await callback.answer("⏳ Начисляю энергию...")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "⏳ <b>Массовое начисление энергии...</b>\nПожалуйста, подожди.",
        message_id=callback.message.message_id,
    )

    users = await get_all_users()
    account_ids = list({str(u["account_id"]) for u in users if u.get("tg_id") and u.get("account_id")})

    credited = 0
    failed = 0
    for acc_id in account_ids:
        try:
            ok = await add_energy_by_account(acc_id, amount)
            if ok:
                credited += 1
            else:
                failed += 1
        except Exception as e:
            failed += 1
            logger.debug(f"Mass energy failed for account={acc_id}: {e}")
        await asyncio.sleep(0.02)

    logger.info(
        f"TG Admin {callback.from_user.id} mass energy +{amount} done: credited={credited}, failed={failed}"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        (
            f"🎁 <b>Массовое начисление завершено (+{amount} ✨)</b>\n\n"
            f"✅ Начислено: <b>{credited}</b>\n"
            f"❌ Ошибок: <b>{failed}</b>"
        ),
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )


def _format_feedback_item(fb: dict) -> str:
    fb_id = fb.get("id", "—")
    rating = fb.get("rating", "—")
    service = html.escape(str(fb.get("service_name") or "Сервис"))
    user_id = fb.get("user_id", "—")
    comment = str(fb.get("comment") or "").strip()
    safe_comment = html.escape(comment) if comment else "<i>без комментария</i>"
    if len(safe_comment) > 220:
        safe_comment = safe_comment[:217].rstrip() + "..."
    return f"• <b>#{fb_id}</b> | ⭐ {rating}/5 | {service} (<code>{user_id}</code>)\n  {safe_comment}"


@router.callback_query(F.data == "tg_adm:feedbacks")
async def cb_admin_feedbacks(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await callback.answer()
    unposted = await get_unposted_feedbacks(limit=5)
    if unposted:
        fb_ids = [int(fb["id"]) for fb in unposted if fb.get("id") is not None]
        await set_fsm_state(
            platform_key("tg", callback.from_user.id),
            json.dumps({"step": _STEP_FB_VIEW, "fb_ids": fb_ids}),
            ttl=600,
        )
        lines = [_format_feedback_item(fb) for fb in unposted]
        text = "⭐ <b>Неопубликованные отзывы</b>\n\n" + "\n\n".join(lines)
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="✅ Отметить опубликованными", callback_data="tg_adm:fb_mark")],
                [InlineKeyboardButton(text="⬅️ В админ-панель", callback_data="tg_adm:home")],
            ]
        )
    else:
        await _clear_admin_fsm(callback.from_user.id)
        recent = await get_last_feedbacks(limit=5)
        if recent:
            lines = [_format_feedback_item(fb) for fb in recent]
            text = "⭐ <b>Все отзывы опубликованы</b>\n\nПоследние отзывы:\n\n" + "\n\n".join(lines)
        else:
            text = "⭐ <b>Отзывы</b>\n\nОтзывов пока нет."
        kb = _back_home_kb()

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:fb_mark")
async def cb_admin_feedbacks_mark(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    state = await _get_admin_fsm(callback.from_user.id)
    fb_ids = state.get("fb_ids") if state.get("step") == _STEP_FB_VIEW else None
    await _clear_admin_fsm(callback.from_user.id)

    if not fb_ids:
        unposted = await get_unposted_feedbacks(limit=5)
        fb_ids = [int(fb["id"]) for fb in unposted if fb.get("id") is not None]

    if not fb_ids:
        await callback.answer("ℹ️ Нет неопубликованных отзывов.", show_alert=True)
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⭐ <b>Отзывы</b>\n\nНеопубликованных отзывов не найдено.",
            reply_markup=_back_home_kb(),
            message_id=callback.message.message_id,
        )
        return

    ok = await mark_feedbacks_as_posted(fb_ids)
    if ok:
        logger.info(f"TG Admin {callback.from_user.id} marked feedbacks as posted: {fb_ids}")
        await callback.answer("✅ Отзывы отмечены опубликованными")
        text = f"✅ <b>Отзывы ({len(fb_ids)}) отмечены как опубликованные.</b>"
    else:
        await callback.answer("❌ Не удалось обновить отзывы.", show_alert=True)
        text = "❌ <b>Не удалось отметить отзывы как опубликованные.</b> Проверь логи."

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:channel_post")
async def cb_admin_channel_post(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    if not os.getenv("TG_CHANNEL_ID", "").strip():
        await callback.answer("⚠️ TG_CHANNEL_ID не задан.", show_alert=True)
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ <b>Свой пост в TG-канал</b>\n\nПеременная окружения <code>TG_CHANNEL_ID</code> не задана.",
            reply_markup=_back_home_kb(),
            message_id=callback.message.message_id,
        )
        return

    await callback.answer()
    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_CHANNEL_POST}),
        ttl=600,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        (
            "✍️ <b>Свой пост в Telegram-канал</b>\n\n"
            "Отправь текст поста (или фото с подписью) следующим сообщением.\n"
            "Бот опубликует его в канал от лица канала и автоматически добавит кнопку <b>🔮 Открыть Оракула</b>."
        ),
        reply_markup=_cancel_kb(),
        message_id=callback.message.message_id,
    )


@router.message(_AdminFsmFilter(_STEP_CHANNEL_POST, allow_media=True))
async def msg_admin_channel_post(message: Message) -> None:
    if not message.from_user or not message.bot:
        return

    html_body = (message.html_text or "").strip()
    photo_file_id = message.photo[-1].file_id if message.photo else None

    if not html_body and not photo_file_id:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Отправь текст или фото с подписью:",
            reply_markup=_cancel_kb(),
        )
        return

    if photo_file_id and len(html_body) > 1024:
        await ghost_edit(
            message.bot,
            message.chat.id,
            f"⚠️ Подпись к фото слишком длинная ({len(html_body)}/1024 символов). Сократи текст и отправь снова:",
            reply_markup=_cancel_kb(),
        )
        return

    await set_fsm_state(
        platform_key("tg", message.from_user.id),
        json.dumps(
            {
                "step": _STEP_CHANNEL_POST_CONFIRM,
                "html_text": html_body,
                "photo_file_id": photo_file_id,
            }
        ),
        ttl=600,
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Опубликовать в канал", callback_data="tg_adm:channel_post_go")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg_adm:home")],
        ]
    )
    media_label = "Фото + подпись" if photo_file_id else "Текст"
    preview = html_body[:350] + ("..." if len(html_body) > 350 else "")
    await ghost_edit(
        message.bot,
        message.chat.id,
        (
            f"✍️ <b>Подтверждение поста в канал</b> ({media_label})\n\n"
            f"{preview or '<i>без подписи</i>'}"
        ),
        reply_markup=kb,
    )


@router.callback_query(F.data == "tg_adm:channel_post_go")
async def cb_admin_channel_post_go(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    state = await _get_admin_fsm(callback.from_user.id)
    if state.get("step") != _STEP_CHANNEL_POST_CONFIRM:
        await callback.answer("⚠️ Черновик поста устарел.", show_alert=True)
        await _render_home(callback.bot, callback.message.chat.id, message_id=callback.message.message_id)
        return

    html_body = str(state.get("html_text") or "")
    photo_file_id = state.get("photo_file_id")
    await _clear_admin_fsm(callback.from_user.id)

    await callback.answer("⏳ Публикую в канал...")
    ok = await publish_custom_to_tg_channel(
        callback.bot,
        text=html_body,
        photo_file_id=str(photo_file_id) if photo_file_id else None,
        parse_mode=ParseMode.HTML,
    )
    if ok:
        text = "✅ <b>Свой пост опубликован в Telegram-канал!</b>"
    else:
        text = "❌ <b>Не удалось опубликовать пост.</b> Проверь <code>TG_CHANNEL_ID</code> и права бота в канале."

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg_adm:reply:"))
async def cb_admin_reply(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    raw_id = callback.data.removeprefix("tg_adm:reply:").strip()
    if not raw_id.lstrip("-").isdigit():
        await callback.answer("⚠️ Некорректный tg_id.", show_alert=True)
        return

    target_tg_id = int(raw_id)
    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_REPLY, "target_tg_id": target_tg_id}),
        ttl=600,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"💬 <b>Ответ пользователю</b> <code>{target_tg_id}</code>\n\nОтправь текст ответа:",
        reply_markup=_cancel_kb(),
        message_id=callback.message.message_id,
    )
    await callback.answer()


@router.message(_AdminFsmFilter(_STEP_REPLY))
async def msg_admin_reply(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    state = await _get_admin_fsm(message.from_user.id)
    target_tg_id = state.get("target_tg_id")
    await _clear_admin_fsm(message.from_user.id)

    if not target_tg_id:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Получатель не найден или сессия ответа истекла.",
            reply_markup=_back_home_kb(),
        )
        return

    try:
        await message.bot.send_message(
            chat_id=int(target_tg_id),
            text=f"💌 <b>Ответ от поддержки:</b>\n\n{html.escape(message.text)}",
            parse_mode="HTML",
        )
        logger.info(f"TG Admin {message.from_user.id} sent support reply to tg_id={target_tg_id}")
        await ghost_edit(
            message.bot,
            message.chat.id,
            f"✅ <b>Ответ отправлен пользователю</b> <code>{target_tg_id}</code>.",
            reply_markup=_back_home_kb(),
        )
    except Exception as e:
        logger.error(f"Ошибка отправки ответа поддержки tg_id={target_tg_id}: {e}")
        await ghost_edit(
            message.bot,
            message.chat.id,
            f"❌ <b>Не удалось отправить ответ пользователю</b> <code>{target_tg_id}</code>.",
            reply_markup=_back_home_kb(),
        )


@router.message(Command("give"))
async def cmd_give(message: Message, command: CommandObject) -> None:
    if not message.from_user or not _is_admin(message.from_user.id):
        return

    parts = (command.args or "").split()
    if len(parts) != 2:
        await message.answer("Использование: <code>/give &lt;tg_id&gt; &lt;amount&gt;</code>")
        return

    try:
        target_tg_id = int(parts[0])
        amount = int(parts[1])
    except ValueError:
        await message.answer("⚠️ Ожидаются целые числа: <code>/give &lt;tg_id&gt; &lt;amount&gt;</code>")
        return

    if amount <= 0:
        await message.answer("⚠️ Количество энергии должно быть положительным числом.")
        return

    user = await get_user_by_tg(target_tg_id)
    if not user or not user.get("account_id"):
        await message.answer(f"⚠️ Пользователь с tg_id <code>{target_tg_id}</code> не найден.")
        return

    account_id = str(user["account_id"])
    if await add_energy_by_account(account_id, amount):
        logger.info(f"Admin {message.from_user.id} gave {amount} energy to tg_id={target_tg_id} (account={account_id})")
        await message.answer(
            f"✅ Пользователю <code>{target_tg_id}</code> начислено <b>+{amount} ✨</b>"
        )
    else:
        await message.answer("❌ Не удалось начислить энергию. Проверь логи.")
