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
from cache import acquire_distributed_lock, get_fsm_state, platform_key, release_distributed_lock, set_fsm_state
from database import (
    add_energy_by_account,
    count_events_since,
    get_all_users,
    get_last_feedbacks,
    get_new_tg_users_since,
    get_recent_events,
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
_STEP_PROMO_CREATE = "tg_adm_promo_create"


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
                InlineKeyboardButton(text="👥 Участники", callback_data="tg_adm:users:0"),
            ],
            [
                InlineKeyboardButton(text="🔍 Найти юзера", callback_data="tg_adm:search"),
                InlineKeyboardButton(text="🧭 Монитор", callback_data="tg_adm:monitor"),
            ],
            [
                InlineKeyboardButton(text="🧰 Инструменты", callback_data="tg_admx:tools"),
            ],
            [
                InlineKeyboardButton(text="📈 Воронка", callback_data="tg_admx:funnel"),
                InlineKeyboardButton(text="⏱ Активность", callback_data="tg_admx:activity"),
            ],
            [
                InlineKeyboardButton(text="📢 Рассылка", callback_data="tg_adm:broadcast"),
                InlineKeyboardButton(text="📸 Instagram", callback_data="tg_adm:ig"),
            ],
            [
                InlineKeyboardButton(text="📣 Автопост в канал", callback_data="tg_adm:autopost"),
                InlineKeyboardButton(text="✍️ Свой пост в канал", callback_data="tg_adm:channel_post"),
            ],
            [
                InlineKeyboardButton(text="🎁 Массовая энергия", callback_data="tg_adm:mass_energy"),
                InlineKeyboardButton(text="🎟 Создать промокод", callback_data="tg_adm:promo_create"),
            ],
            [
                InlineKeyboardButton(text="⭐ Отзывы", callback_data="tg_adm:feedbacks"),
                InlineKeyboardButton(text="☀️ Сторис-промо 100 ✨", callback_data="tg_adm:promo_story_now"),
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
        [InlineKeyboardButton(text="📜 Действия юзера", callback_data=f"tg_adm:user_act:{token}")],
    ]
    if user.get("tg_id"):
        rows.append([InlineKeyboardButton(text="💬 Ответить", callback_data=f"tg_adm:reply:{int(user['tg_id'])}")])
    blocked = bool(isinstance(user.get("purchased_sections"), dict) and user["purchased_sections"].get("admin_blocked"))
    rows.append(
        [
            InlineKeyboardButton(text="✏️ Начислить", callback_data=f"tg_admx:give:{token}"),
            InlineKeyboardButton(text="🔻 Списать", callback_data=f"tg_admx:take:{token}"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(
                text="☀️ Разморозить" if blocked else "🚫 Заморозить",
                callback_data=f"tg_admx:block:{token}",
            ),
            InlineKeyboardButton(text="👑 Отозвать VIP", callback_data=f"tg_admx:unvip:{token}"),
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text="📝 Заметка", callback_data=f"tg_admx:note:{token}"),
            InlineKeyboardButton(text="🧹 Сброс FSM", callback_data=f"tg_admx:reset_fsm:{token}"),
        ]
    )
    if user.get("tg_id"):
        rows.append(
            [
                InlineKeyboardButton(
                    text="🔗 Открыть профиль",
                    url=f"tg://user?id={int(user['tg_id'])}",
                ),
                InlineKeyboardButton(text="🔄 Обновить", callback_data=f"tg_adm:card:{token}"),
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(text="👥 К списку", callback_data="tg_adm:users:0"),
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
    sub_bot = "✅ Да" if user.get("is_subscribed", True) is not False else "❌ Отписан"

    now_utc = datetime.datetime.now(datetime.timezone.utc)
    vip_exp = _parse_vip_expiry(user)
    if vip_exp and vip_exp > now_utc:
        vip_status = f"👑 Активен до {vip_exp.strftime('%d.%m.%Y %H:%M')} UTC"
    else:
        vip_status = "⚪ Не активен"

    purchased = user.get("purchased_sections") or {}
    if not isinstance(purchased, dict):
        purchased = {}

    cod_last = purchased.get("card_of_day_last_used")
    cod_status = html.escape(str(cod_last)[:19].replace("T", " ")) if cod_last else "Готова"

    # Источник / ссылка входа
    utm_source = purchased.get("utm_source")
    start_link = purchased.get("start_link")
    referrer_id = purchased.get("referrer_id")
    if start_link:
        source_str = f"<code>{html.escape(str(start_link))}</code>"
    elif utm_source:
        clean_src = html.escape(str(utm_source))
        source_str = f"<code>https://t.me/ANTITAR_BOT?start={clean_src}</code>"
    elif referrer_id:
        source_str = f"Реферал от TG ID <code>{html.escape(str(referrer_id))}</code>"
    else:
        source_str = "Прямой вход"

    created_raw = user.get("created_at")
    created_str = _fmt_msk(str(created_raw)) if created_raw else "—"

    birth_date = user.get("birth_date") or "—"
    zodiac = user.get("zodiac_sign") or ""
    birth_line = f"{html.escape(str(birth_date))}" + (f" ({html.escape(str(zodiac))})" if zodiac else "")

    active_skin = html.escape(str(user.get("active_skin") or "olesya"))
    owned_skins = purchased.get("skins") if isinstance(purchased.get("skins"), list) else []
    skins_extra = f" (куплено: {len(owned_skins)})" if owned_skins else ""

    referrals = int(user.get("active_referrals_count") or 0)

    tags_raw = user.get("tags")
    if isinstance(tags_raw, list):
        tags_str = ", ".join(str(t) for t in tags_raw if t)[:160]
    elif tags_raw:
        tags_str = str(tags_raw)[:160]
    else:
        tags_str = ""
    tags_line = f"\n• 🏷 Теги: <i>{html.escape(tags_str)}</i>" if tags_str else ""

    note = purchased.get("admin_note")
    note_line = f"\n• 📝 Заметка: <i>{html.escape(str(note))[:200]}</i>" if note else ""
    blocked = bool(purchased.get("admin_blocked"))
    block_line = "\n• 🚫 <b>АККАУНТ ЗАМОРОЖЕН</b>" if blocked else ""

    prefix = f"{notice}\n\n" if notice else ""
    return (
        f"{prefix}"
        f"👤 <b>Карточка пользователя</b>\n\n"
        f"• Имя: <b>{name}</b> ({username})\n"
        f"• TG ID: <code>{tg_id}</code> | VK ID: <code>{vk_id}</code>\n"
        f"• 📅 Вход: <code>{created_str}</code>\n"
        f"• 🔗 Источник: {source_str}\n"
        f"• Регистрация: {registered} | Рассылка: {sub_bot}\n"
        f"• 🎂 Дата рождения: {birth_line}\n"
        f"• 🎭 Наставник: <code>{active_skin}</code>{skins_extra}\n"
        f"• Баланс: <b>{balance} ✨</b> | 🤝 Рефералов: <b>{referrals}</b>\n"
        f"• VIP: {vip_status}\n"
        f"• Карта дня КД: <code>{cod_status}</code>{tags_line}{note_line}{block_line}"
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


# ------------------------------------------------------------ Монитор ----

_EVENT_ICONS = {
    "tg_message": "💬",
    "tg_callback": "🔘",
    "tg_error": "🚨",
    "tg_new_user": "🆕",
    "payment_success": "💎",
    "energy_purchased": "💎",
    "message_received": "💬",
    "ux_interaction": "🔘",
    "state_transition": "🧭",
    "registration": "📝",
}

_MSK = datetime.timezone(datetime.timedelta(hours=3), name="MSK")
_PAGE_SIZE = 15


def _fmt_msk(iso: Optional[str]) -> str:
    """ISO-время Supabase -> строка 'DD.MM HH:MM' в МСК."""
    try:
        dt = datetime.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(_MSK).strftime("%d.%m %H:%M")
    except Exception:
        return "??"


def _event_detail(action: str, meta: dict) -> str:
    if action == "tg_message":
        # Текст сообщений не показываем (решение владельца 2026-12) -
        # ни новый (не пишется), ни старый из уже накопленных строк журнала:
        # только команду или длину текста
        cmd = str(meta.get("cmd") or "")
        if cmd:
            return cmd
        text_len = meta.get("text_len")
        return f"<текст, {text_len} симв.>" if text_len else "<текст>"
    if action == "tg_callback":
        return str(meta.get("cb", ""))
    if action == "tg_error":
        return str(meta.get("err", ""))
    if action == "tg_new_user":
        return f"источник: {meta.get('source', 'direct')}"
    if action == "payment_success":
        return (
            f"{meta.get('provider', '')} · {meta.get('amount', '')} → "
            f"+{meta.get('energy', '')} ✨"
        )
    return f"· {action}"


def _event_row(ev: dict, tag: str = "") -> str:
    meta = ev.get("metadata") if isinstance(ev.get("metadata"), dict) else {}
    action = str(ev.get("action") or "")
    detail = _event_detail(action, meta)
    icon = _EVENT_ICONS.get(action, "🔮")
    prefix = f"[{tag}] " if tag else ""
    return (
        f"<code>{_fmt_msk(ev.get('created_at'))}</code> {prefix}"
        f"<code>{ev.get('user_id', '?')}</code> {icon} {html.escape(detail[:110])}"
    )


def _monitor_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📜 Журнал событий", callback_data="tg_adm:act:0"),
                InlineKeyboardButton(text="🚨 Ошибки 24ч", callback_data="tg_adm:errors"),
            ],
            [InlineKeyboardButton(text="🆕 Новые за 24ч", callback_data="tg_adm:new_users")],
            [
                InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_adm:monitor"),
                InlineKeyboardButton(text="⬅️ В админку", callback_data="tg_adm:home"),
            ],
        ]
    )


@router.callback_query(F.data.startswith("tg_adm:users:"))
async def cb_admin_users_list(callback: CallbackQuery) -> None:
    if not callback.from_user or not _is_admin(callback.from_user.id):
        await callback.answer("Нет доступа", show_alert=True)
        return
    await callback.answer()
    try:
        page = max(0, int((callback.data or "").removeprefix("tg_adm:users:")))
    except ValueError:
        page = 0

    users = await get_all_users()
    # Сортируем от новых к старым (created_at desc, fallback id desc)
    def _sort_key(u: dict) -> tuple:
        created = str(u.get("created_at") or "")
        uid = int(u.get("id") or 0) if str(u.get("id") or "").isdigit() else 0
        return (created, uid)

    sorted_users = sorted(users or [], key=_sort_key, reverse=True)
    total = len(sorted_users)
    per_page = 8
    total_pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, total_pages - 1)
    chunk = sorted_users[page * per_page : (page + 1) * per_page]

    lines = [f"👥 <b>Участники (от новых к старым)</b>\nВсего: <b>{total}</b> · Стр. <b>{page + 1}/{total_pages}</b>\n"]
    rows: list[list[InlineKeyboardButton]] = []

    for idx, u in enumerate(chunk, start=page * per_page + 1):
        name = str(u.get("first_name") or "Без имени").strip()
        bal = int(u.get("balance") or 0)
        plat = "TG" if u.get("tg_id") else "VK"
        purchased = u.get("purchased_sections") if isinstance(u.get("purchased_sections"), dict) else {}
        src = purchased.get("utm_source") or (f"ref:{purchased['referrer_id']}" if purchased.get("referrer_id") else "")
        src_badge = f" · {src}" if src else ""
        created_short = _fmt_msk(str(u.get("created_at") or "")) if u.get("created_at") else "—"

        lines.append(
            f"{idx}. <b>{html.escape(name[:22])}</b> [{plat}] · {bal} ✨ · <code>{created_short}</code>"
            + (f" · <i>{html.escape(str(src)[:20])}</i>" if src else "")
        )
        token = _user_target_token(u)
        btn_label = f"{idx}. {name[:18]} ({bal} ✨{src_badge[:14]})"
        rows.append([InlineKeyboardButton(text=btn_label, callback_data=f"tg_adm:card:{token}")])

    nav_row: list[InlineKeyboardButton] = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="⬅️ Пред.", callback_data=f"tg_adm:users:{page - 1}"))
    if page + 1 < total_pages:
        nav_row.append(InlineKeyboardButton(text="След. ➡️", callback_data=f"tg_adm:users:{page + 1}"))
    if nav_row:
        rows.append(nav_row)

    rows.append([
        InlineKeyboardButton(text="🔄 Обновить", callback_data=f"tg_adm:users:{page}"),
        InlineKeyboardButton(text="⬅️ В админ-панель", callback_data="tg_adm:home"),
    ])

    if callback.message:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "\n".join(lines),
            message_id=callback.message.message_id,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )


@router.callback_query(F.data == "tg_adm:monitor")
async def cb_admin_monitor(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await callback.answer("⏳ Собираю монитор...")
    events, total_events = await get_recent_events(limit=8, action_prefix="tg_")
    n_err_24h = await count_events_since("tg_error", hours=24)
    n_ev_24h = await count_events_since("tg_", hours=24)
    new_users, n_new_24h = await get_new_tg_users_since(hours=24, limit=5)

    last_rows = "\n".join(_event_row(ev) for ev in events) or "<i>Пока пусто</i>"
    new_lines = "\n".join(
        f"• {_fmt_msk(u.get('created_at'))} <code>{u.get('tg_id')}</code> "
        f"{html.escape(str(u.get('first_name') or 'Без имени'))[:32]}"
        for u in new_users
    ) or "<i>Пока нет</i>"

    err_label = "✅" if n_err_24h == 0 else ("⚠️" if n_err_24h <= 3 else "🔥")
    text = (
        f"🧭 <b>Монитор активности</b> <i>(МСК)</i>\n\n"
        f"🆕 Новые за 24ч: <b>{n_new_24h}</b>\n"
        f"📊 Событий за 24ч: <b>{n_ev_24h}</b>\n"
        f"{err_label} Ошибок за 24ч: <b>{n_err_24h}</b>\n\n"
        f"<b>🆕 Последние регистрации:</b>\n{new_lines}\n\n"
        f"<b>⚡ Последние действия:</b>\n{last_rows}"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_monitor_kb(),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg_adm:act:"))
async def cb_admin_activity(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    raw = callback.data.removeprefix("tg_adm:act:")
    offset = int(raw) if raw.isdigit() else 0
    await callback.answer()

    events, total = await get_recent_events(limit=_PAGE_SIZE, offset=offset, action_prefix="tg_")
    rows = "\n".join(_event_row(ev) for ev in events) or "<i>Журнал пуст</i>"
    text = (
        f"📜 <b>Журнал событий</b> <i>(стр. {offset // _PAGE_SIZE + 1}, всего {total})</i>\n\n"
        f"{rows}"
    )

    nav: list[InlineKeyboardButton] = []
    if offset > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"tg_adm:act:{max(0, offset - _PAGE_SIZE)}"))
    if offset + _PAGE_SIZE < total:
        nav.append(InlineKeyboardButton(text="Дальше ➡️", callback_data=f"tg_adm:act:{offset + _PAGE_SIZE}"))
    kb_rows = [nav] if nav else []
    kb_rows.append([InlineKeyboardButton(text="🧭 В монитор", callback_data="tg_adm:monitor")])
    kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:errors")
async def cb_admin_errors(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await callback.answer("⏳ Загружаю ошибки...")
    events, total = await get_recent_events(limit=10, action_prefix="tg_error")
    n_24h = await count_events_since("tg_error", hours=24)
    rows = "\n\n".join(_event_row(ev) for ev in events) or "<i>Ошибок нет - звёзды спокойны 🌙</i>"
    text = (
        f"🚨 <b>Журнал ошибок</b> <i>(за 24ч: {n_24h}, всего {total})</i>\n\n"
        f"{rows}"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_adm:errors")],
            [InlineKeyboardButton(text="🧭 В монитор", callback_data="tg_adm:monitor")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:new_users")
async def cb_admin_new_users(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    await callback.answer("⏳ Загружаю новых...")
    users, total = await get_new_tg_users_since(hours=24, limit=15)
    lines = "\n".join(
        f"• {_fmt_msk(u.get('created_at'))} <code>{u.get('tg_id')}</code> "
        f"{html.escape(str(u.get('first_name') or 'Без имени'))[:32]} "
        f"({('@' + html.escape(str(u['tg_username']))) if u.get('tg_username') else 'без @'})"
        for u in users
    ) or "<i>За 24ч новых нет</i>"
    text = f"🆕 <b>Новые пользователи за 24ч</b> <i>(всего: {total})</i>\n\n{lines}"
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_adm:new_users")],
            [InlineKeyboardButton(text="🧭 В монитор", callback_data="tg_adm:monitor")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg_adm:card:"))
async def cb_admin_card(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    token = callback.data.removeprefix("tg_adm:card:")
    user = await _resolve_user_by_token(token)
    await callback.answer()
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"⚠️ Пользователь <code>{html.escape(token[:64])}</code> не найден.",
            reply_markup=_back_home_kb(),
            message_id=callback.message.message_id,
        )
        return
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        _format_user_card(user),
        reply_markup=_user_card_kb(user),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg_adm:user_act:"))
async def cb_admin_user_act(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return

    token = callback.data.removeprefix("tg_adm:user_act:")
    user = await _resolve_user_by_token(token)
    if not user:
        await callback.answer("⚠️ Пользователь не найден.", show_alert=True)
        return
    await callback.answer("⏳ Загружаю действия...")

    merged: list[tuple[str, dict]] = []
    tg_id = user.get("tg_id")
    vk_id = user.get("vk_id")
    if tg_id:
        tg_events, _ = await get_recent_events(limit=_PAGE_SIZE, user_id=int(tg_id))
        merged.extend(("TG", ev) for ev in tg_events)
    if vk_id:
        vk_events, _ = await get_recent_events(limit=_PAGE_SIZE, user_id=int(vk_id))
        merged.extend(("VK", ev) for ev in vk_events)

    merged.sort(key=lambda pair: str(pair[1].get("created_at") or ""), reverse=True)
    rows = "\n".join(_event_row(ev, tag=tag) for tag, ev in merged[:_PAGE_SIZE]) or (
        "<i>Действий пока нет</i>"
    )
    text = (
        f"📜 <b>Действия пользователя</b> <code>{html.escape(str(tg_id or vk_id))}</code>\n\n"
        f"{rows}"
    )
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 Обновить", callback_data=f"tg_adm:user_act:{token}"),
                InlineKeyboardButton(text="👤 В карточку", callback_data=f"tg_adm:card:{token}"),
            ]
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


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

    lock_key = "tg_adm:broadcast_lock"
    if not await acquire_distributed_lock(lock_key, ttl=600):
        await callback.answer("⏳ Рассылка уже выполняется.", show_alert=True)
        return

    await callback.answer("⏳ Запускаю рассылку в фоне...")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "⏳ <b>Рассылка запущена в фоне...</b>\nОтчёт придёт по завершении.",
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )

    bot = callback.bot
    admin_id = callback.from_user.id
    chat_id = callback.message.chat.id

    async def _run_broadcast() -> None:
        from aiogram.exceptions import TelegramRetryAfter

        try:
            users = await get_all_users()
            tg_ids = list({int(u["tg_id"]) for u in users if u.get("tg_id")})
            sent = 0
            failed = 0
            for uid in tg_ids:
                try:
                    await bot.send_message(chat_id=uid, text=draft, parse_mode=None)
                    sent += 1
                except TelegramRetryAfter as e:
                    await asyncio.sleep(min(float(e.retry_after) + 0.5, 10.0))
                    try:
                        await bot.send_message(chat_id=uid, text=draft, parse_mode=None)
                        sent += 1
                    except Exception:
                        failed += 1
                except Exception as e:
                    failed += 1
                    logger.debug(f"Broadcast send failed for tg_id={uid}: {e}")
                await asyncio.sleep(0.05)

            logger.info(f"TG Admin {admin_id} broadcast done: sent={sent}, failed={failed}")
            await bot.send_message(
                chat_id=chat_id,
                text=(
                    "📢 <b>Рассылка завершена</b>\n\n"
                    f"✅ Доставлено: <b>{sent}</b>\n"
                    f"❌ Ошибок: <b>{failed}</b>"
                ),
                reply_markup=_back_home_kb(),
            )
        finally:
            await release_distributed_lock(lock_key)

    asyncio.create_task(_run_broadcast())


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
    plain_body = (message.text or message.caption or "").strip()
    preview_raw = plain_body[:350] + ("..." if len(plain_body) > 350 else "")
    preview = html.escape(preview_raw)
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

    if amount <= 0 or amount > 100000:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Ожидается целое число от <code>1</code> до <code>100000</code> (например, <code>100</code>). Попробуй ещё раз:",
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

    lock_key = "tg_adm:mass_energy_lock"
    if not await acquire_distributed_lock(lock_key, ttl=600):
        await callback.answer("⏳ Массовое начисление уже выполняется.", show_alert=True)
        return

    await callback.answer("⏳ Запускаю начисление в фоне...")
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "⏳ <b>Массовое начисление энергии запущено в фоне...</b>\nОтчёт придёт по завершении.",
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )

    bot = callback.bot
    admin_id = callback.from_user.id
    chat_id = callback.message.chat.id

    async def _run_mass_energy() -> None:
        try:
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
                f"TG Admin {admin_id} mass energy +{amount} done: credited={credited}, failed={failed}"
            )
            await bot.send_message(
                chat_id=chat_id,
                text=(
                    f"🎁 <b>Массовое начисление завершено (+{amount} ✨)</b>\n\n"
                    f"✅ Начислено: <b>{credited}</b>\n"
                    f"❌ Ошибок: <b>{failed}</b>"
                ),
                reply_markup=_back_home_kb(),
            )
        finally:
            await release_distributed_lock(lock_key)

    asyncio.create_task(_run_mass_energy())


def _format_feedback_item(fb: dict) -> str:
    fb_id = fb.get("id", "—")
    rating = fb.get("rating", "—")
    service = html.escape(str(fb.get("service_name") or "Сервис"))
    user_id = fb.get("user_id", "—")
    comment = str(fb.get("comment") or "").strip()
    if comment:
        if len(comment) > 220:
            comment = comment[:217].rstrip() + "..."
        safe_comment = html.escape(comment)
    else:
        safe_comment = "<i>без комментария</i>"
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

    if amount <= 0 or amount > 1_000_000_000:
        await message.answer("⚠️ Количество энергии должно быть от 1 до 1 000 000 000.")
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


# ─────────────────────────── Генератор промокодов ───────────────────────────


@router.callback_query(F.data == "tg_adm:promo_create")
async def cb_admin_promo_create(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return
    await callback.answer()
    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_PROMO_CREATE}),
        ttl=600,
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        (
            "🎟 <b>Создание промокода</b>\n\n"
            "Отправь параметры в формате:\n"
            "<code>&lt;энергия&gt; &lt;активаций&gt; [свой_код]</code>\n\n"
            "Примеры:\n"
            "• <code>100 10</code> — 100 ✨ на 10 человек (код сгенерируется сам)\n"
            "• <code>250 5 STORY25</code> — 250 ✨ на 5 человек с кодом STORY25\n\n"
            "Правило: <b>1 активация в руки</b> (после каждого юзера остаётся на 1 меньше)."
        ),
        reply_markup=_cancel_kb(),
        message_id=callback.message.message_id,
    )


@router.message(_AdminFsmFilter(_STEP_PROMO_CREATE))
async def msg_admin_promo_create(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return
    parts = message.text.strip().split()
    if len(parts) < 2 or not parts[0].isdigit() or not parts[1].isdigit():
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Введи два числа: <code>&lt;энергия&gt; &lt;активаций&gt; [код]</code>\nНапример: <code>100 10</code>",
            reply_markup=_cancel_kb(),
        )
        return

    energy = int(parts[0])
    max_uses = int(parts[1])
    if energy <= 0 or energy > 100000 or max_uses <= 0 or max_uses > 10000:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Энергия должна быть от 1 до 100000, активаций — от 1 до 10000.",
            reply_markup=_cancel_kb(),
        )
        return

    from database.core import create_hidden_promo, generate_promo_code

    code = parts[2].strip().upper() if len(parts) >= 3 else generate_promo_code("TAROT")
    created = await create_hidden_promo(code, energy, max_uses)
    await _clear_admin_fsm(message.from_user.id)

    if not created:
        await ghost_edit(
            message.bot,
            message.chat.id,
            f"❌ Не удалось создать промокод <code>{code}</code> (возможно, такой код уже существует).",
            reply_markup=_back_home_kb(),
        )
        return

    await ghost_edit(
        message.bot,
        message.chat.id,
        (
            f"✅ <b>Промокод создан!</b>\n\n"
            f"🎟 Код: <code>{code}</code>\n"
            f"✨ Номинал: <b>{energy} ✨</b>\n"
            f"👥 Лимит: <b>{max_uses}</b> активаций (строго 1 в руки)\n"
            f"🔗 Быстрая ссылка:\n<code>https://t.me/ANTITAR_BOT?start=promo_{code}</code>"
        ),
        reply_markup=_back_home_kb(),
    )


@router.callback_query(F.data == "tg_adm:promo_story_now")
async def cb_admin_promo_story_now(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return
    await callback.answer("⏳ Генерирую и публикую сторис...")
    from bots.tg.ig_responder import send_daily_story_promo

    res = await send_daily_story_promo(force=True, energy_override=100)
    if res.get("ok"):
        story_id = res.get("story_id") or ""
        status_line = (
            f"📸 Опубликовано в Instagram Stories (<code>{story_id}</code>)"
            if story_id
            else "⚠️ Промокод создан, но публикация в IG Stories не прошла (проверь логи Render)."
        )
        text = (
            f"✅ <b>Тестовая сторис-промо готова!</b>\n\n"
            f"🎟 Код: <code>{res['code']}</code>\n"
            f"✨ Номинал: <b>{res['energy']} ✨</b> · Лимит: <b>{res['max_uses']}</b> (1 в руки)\n"
            f"{status_line}"
        )
    else:
        text = f"❌ Ошибка: {res.get('error', 'unknown')}"
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_back_home_kb(),
        message_id=callback.message.message_id,
    )
