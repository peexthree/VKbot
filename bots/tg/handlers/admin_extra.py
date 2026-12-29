"""Расширенная админ-панель Telegram-бота: инструменты, воронка, активность,
сегментная рассылка, заморозка, заметки и произвольное начисление."""

import asyncio
import csv
import datetime
import html
import io
import json
import os
import re
import time

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from loguru import logger

from bots.tg.handlers.admin import (
    _AdminFsmFilter,
    _back_home_kb,
    _cancel_kb,
    _fmt_msk,
    _format_user_card,
    _get_admin_fsm,
    _is_admin,
    _parse_vip_expiry,
    _resolve_user_by_token,
    _user_card_kb,
)
from bots.tg.monitoring import MUTE_ALL_KEY, _mute_key, monitor_stats, queue_alert
from bots.tg.ui import ghost_edit
from cache import (
    acquire_distributed_lock,
    get_system_config,
    platform_key,
    release_distributed_lock,
    set_fsm_state,
    set_system_config,
)
from database import (
    add_energy_by_account,
    count_events_since,
    get_all_users,
    get_recent_events,
    get_user_by_tg,
    get_user_count,
    spend_user_balance_by_account,
    update_user_by_account_id,
)

router = Router(name="admin_extra")

_STEP_GIVE = "tg_admx_give"
_STEP_NOTE = "tg_admx_note"
_STEP_BC_TEXT = "tg_admx_bc_text"

_MAX_GIVE = 1_000_000


def _kb(*rows) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[list(r) for r in rows])


async def _guard(callback: CallbackQuery) -> bool:
    if not callback.from_user or not callback.message or not callback.bot:
        return False
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return False
    return True


async def _edit(callback: CallbackQuery, text: str, kb: InlineKeyboardMarkup) -> None:
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


def _plain(user: dict) -> str:
    return html.escape(str(user.get("first_name") or "Без имени"))[:28]


def _hms(seconds: int) -> str:
    h, rem = divmod(max(0, seconds), 3600)
    return f"{h}ч {rem // 60:02d}м"


def _has_purchase(user: dict) -> bool:
    sections = user.get("purchased_sections")
    if isinstance(sections, dict):
        flags = ("sex", "money", "shadow", "final", "all", "oracle_access", "transit_sub")
        if any(bool(sections.get(k)) for k in flags):
            return True
    return bool(user.get("has_full_chart"))


def _is_vip_active(user: dict) -> bool:
    exp = _parse_vip_expiry(user)
    return exp is not None and exp > datetime.datetime.now(datetime.timezone.utc)


# Сегменты сегментной рассылки: ключ -> (подпись, предикат)
_SEGMENTS: dict = {
    "all": ("Все TG-пользователи", lambda u: True),
    "unreg": ("Не прошли онбординг", lambda u: not u.get("is_registered")),
    "reg": ("Зарегистрированные", lambda u: bool(u.get("is_registered"))),
    "nopay": ("Ничего не покупавшие", lambda u: not _has_purchase(u)),
    "lowbal": ("Баланс меньше 100 ✨", lambda u: int(u.get("balance") or 0) < 100),
}


def _rub_amount(meta: dict) -> int:
    """'299 ₽' -> 299; не-RUB / нечисловой формат -> 0."""
    raw = str(meta.get("amount") or "").strip()
    if not raw or ("₽" not in raw and "rub" not in raw.lower()):
        return 0
    match = re.match(r"\s*(\d+)", raw)
    return int(match.group(1)) if match else 0


def _stars_amount(meta: dict) -> int:
    """'75 ⭐' -> 75; иначе 0."""
    raw = str(meta.get("amount") or "").strip()
    if "⭐" not in raw and "xtr" not in raw.lower():
        return 0
    match = re.match(r"\s*(\d+)", raw)
    return int(match.group(1)) if match else 0


def _csv_safe(val: object) -> str:
    s = str(val or "").replace(";", ",")
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


# ---------------------------------------------------------- инструменты ----


def _tools_kb(muted_all: bool, muted_me: bool) -> InlineKeyboardMarkup:
    return _kb(
        [
            InlineKeyboardButton(text="🔔 Тест алерта", callback_data="tg_admx:test_alert"),
            InlineKeyboardButton(text="🧾 Экспорт CSV", callback_data="tg_admx:export"),
        ],
        [
            InlineKeyboardButton(
                text="🔕 Мои: ВЫКЛ" if muted_me else "🔔 Мои: вкл",
                callback_data="tg_admx:mute_me",
            ),
            InlineKeyboardButton(
                text="🔕 Всем: ВЫКЛ" if muted_all else "🔔 Всем: вкл",
                callback_data="tg_admx:mute_all",
            ),
        ],
        [
            InlineKeyboardButton(text="🩺 Системный статус", callback_data="tg_admx:status"),
            InlineKeyboardButton(text="🏆 Топ по балансу", callback_data="tg_admx:top_bal"),
        ],
        [
            InlineKeyboardButton(text="📉 Бросили онбординг", callback_data="tg_admx:stuck"),
            InlineKeyboardButton(text="📊 Топ действий", callback_data="tg_admx:top_act"),
        ],
        [
            InlineKeyboardButton(text="🧹 Чистка неактивных (>7д)", callback_data="tg_admx:cleanup"),
            InlineKeyboardButton(text="🎄 Новый год (+2027 ✨)", callback_data="tg_admx:ny2027"),
        ],
        [
            InlineKeyboardButton(text="🎯 Рассылка по сегменту", callback_data="tg_admx:bc"),
            InlineKeyboardButton(text="⬅️ В админку", callback_data="tg_adm:home"),
        ],
    )


@router.callback_query(F.data == "tg_admx:tools")
async def cb_tools(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer()
    muted_all = await get_system_config(MUTE_ALL_KEY, "0") == "1"
    muted_me = await get_system_config(_mute_key(callback.from_user.id), "0") == "1"
    await _edit(
        callback,
        "🧰 <b>Инструменты админа</b>\n\nВыбери действие:",
        _tools_kb(muted_all, muted_me),
    )


@router.callback_query(F.data == "tg_admx:test_alert")
async def cb_test_alert(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    muted = await get_system_config(MUTE_ALL_KEY, "0") == "1" or (
        await get_system_config(_mute_key(callback.from_user.id), "0") == "1"
    )
    if muted:
        await callback.answer("🔕 Алерты выключены - включи их кнопкой рядом.", show_alert=True)
        return
    queue_alert(
        f"🔔 <b>Тестовый алерт</b>\n\nДоставка работает. {datetime.datetime.now().strftime('%H:%M:%S')}"
    )
    await callback.answer("🔔 Тестовый алерт отправлен")


async def _toggle_mute(callback: CallbackQuery, key: str) -> None:
    was_muted = await get_system_config(key, "0") == "1"
    await set_system_config(key, "0" if was_muted else "1")
    muted_all = await get_system_config(MUTE_ALL_KEY, "0") == "1"
    muted_me = await get_system_config(_mute_key(callback.from_user.id), "0") == "1"
    await callback.answer("🔔 Алерты включены" if was_muted else "🔕 Алерты выключены")
    await _edit(
        callback,
        "🧰 <b>Инструменты админа</b>\n\nВыбери действие:",
        _tools_kb(muted_all, muted_me),
    )


@router.callback_query(F.data == "tg_admx:mute_me")
async def cb_mute_me(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await _toggle_mute(callback, _mute_key(callback.from_user.id))


@router.callback_query(F.data == "tg_admx:mute_all")
async def cb_mute_all(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await _toggle_mute(callback, MUTE_ALL_KEY)


@router.callback_query(F.data == "tg_admx:status")
async def cb_status(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer("⏳ Проверяю...")
    stats = monitor_stats()
    from bots.tg.scheduler import _scheduler
    from cache import redis_client

    try:
        redis_ok = bool(await redis_client.ping())
    except Exception as e:  # noqa: BLE001
        redis_ok = False
        logger.debug(f"status: redis ping failed: {e}")
    db_started = time.monotonic()
    total_users = await get_user_count()
    db_ms = int((time.monotonic() - db_started) * 1000)
    errors_24h = await count_events_since("tg_error", hours=24)
    webhook = os.getenv("USE_WEBHOOKS", "false").lower() == "true"
    text = (
        f"🩺 <b>Системный статус</b>\n\n"
        f"• Аптайм: <b>{_hms(stats['uptime_sec'])}</b>\n"
        f"• Redis: {'✅ на связи' if redis_ok else '❌ НЕ ОТВЕЧАЕТ'}\n"
        f"• База: {'✅' if db_ms < 2000 else '⚠️ медленно'}, ответ за <b>{db_ms} мс</b> (юзеров: {total_users})\n"
        f"• Планировщик: {'▶️ работает' if _scheduler is not None and _scheduler.running else '⏸ остановлен'}\n"
        f"• Воркер алертов: {'✅ жив' if stats['worker_alive'] else '❌ мёртв'}\n"
        f"• Очередь алертов: <b>{stats['queue_size']}</b> (отправлено {stats['sent']}, пропущено {stats['dropped']})\n"
        f"• Режим: <b>{'webhook' if webhook else 'polling'}</b>\n"
        f"• Ошибок за 24ч: <b>{errors_24h}</b>"
    )
    await _edit(
        callback,
        text,
        _kb(
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_admx:status")],
            [InlineKeyboardButton(text="⬅️ В инструменты", callback_data="tg_admx:tools")],
        ),
    )


@router.callback_query(F.data == "tg_admx:export")
async def cb_export(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer("⏳ Собираю CSV...")
    users = [u for u in await get_all_users() if u.get("tg_id")]
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")
    writer.writerow(["tg_id", "vk_id", "username", "name", "balance", "registered", "vip_until", "created_at"])
    for u in users:
        writer.writerow(
            [
                u.get("tg_id"),
                u.get("vk_id") or "",
                _csv_safe(u.get("tg_username") or ""),
                _csv_safe(u.get("first_name") or ""),
                int(u.get("balance") or 0),
                "да" if u.get("is_registered") else "нет",
                str(u.get("vip_unlimited_expires_at") or "")[:19],
                str(u.get("created_at") or "")[:19],
            ]
        )
    data = ("\ufeff" + buf.getvalue()).encode("utf-8")
    fname = f"tg_users_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    try:
        await callback.bot.send_document(
            chat_id=callback.message.chat.id,
            document=BufferedInputFile(data, filename=fname),
            caption=f"📤 Выгрузка Telegram-пользователей: {len(users)} строк. CSV, разделитель «;».",
        )
    except Exception as e:  # noqa: BLE001
        logger.error(f"admin export failed: {e}")
        await _edit(
            callback,
            "❌ <b>Не удалось отправить CSV-файл.</b> Проверь логи.",
            _kb([InlineKeyboardButton(text="⬅️ В инструменты", callback_data="tg_admx:tools")]),
        )
        return
    await _edit(
        callback,
        "✅ <b>CSV отправлен отдельным сообщением.</b>",
        _kb([InlineKeyboardButton(text="⬅️ В инструменты", callback_data="tg_admx:tools")]),
    )


@router.callback_query(F.data == "tg_admx:top_bal")
async def cb_top_bal(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer("⏳ Считаю...")
    users = [u for u in await get_all_users() if u.get("tg_id")]
    top = sorted(users, key=lambda u: int(u.get("balance") or 0), reverse=True)[:10]
    lines = "\n".join(
        f"{i}. <code>{u['tg_id']}</code> {_plain(u)} - <b>{int(u.get('balance') or 0)} ✨</b>"
        for i, u in enumerate(top, 1)
    )
    await _edit(
        callback,
        f"🏆 <b>Топ-10 по балансу энергии</b>\n\n{lines or '<i>Пусто</i>'}",
        _kb([InlineKeyboardButton(text="⬅️ В инструменты", callback_data="tg_admx:tools")]),
    )


@router.callback_query(F.data == "tg_admx:top_act")
async def cb_top_act(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer("⏳ Считаю...")
    events, total = await get_recent_events(limit=1000, action_prefix="tg_")
    counts: dict = {}
    hours: dict = {}
    for ev in events:
        action = str(ev.get("action") or "")
        counts[action] = counts.get(action, 0) + 1
        ts = _fmt_msk(ev.get("created_at"))
        if ts != "??" and len(ts) >= 9:
            hour = ts[:9] + "00"
            hours[hour] = hours.get(hour, 0) + 1
    top_actions = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:10]
    top_hours = sorted(hours.items(), key=lambda kv: kv[1], reverse=True)[:3]
    a_lines = "\n".join(f"• <code>{html.escape(a)}</code> - <b>{c}</b>" for a, c in top_actions)
    h_lines = "\n".join(f"• {html.escape(h)} МСК - <b>{c}</b>" for h, c in top_hours)
    await _edit(
        callback,
        (
            f"📊 <b>Топ действий</b> <i>(последние {len(events)} из {total} событий)</i>\n\n"
            f"{a_lines or '<i>Пусто</i>'}\n\n"
            f"<b>Самые активные часы:</b>\n{h_lines or '-'}"
        ),
        _kb([InlineKeyboardButton(text="⬅️ В инструменты", callback_data="tg_admx:tools")]),
    )


@router.callback_query(F.data == "tg_admx:stuck")
async def cb_stuck(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer("⏳ Ищу...")
    users = [u for u in await get_all_users() if u.get("tg_id") and not u.get("is_registered")]
    users.sort(key=lambda u: str(u.get("created_at") or ""), reverse=True)
    rows: list = []
    buttons: list[InlineKeyboardButton] = []
    for u in users[:8]:
        tg_id = int(u["tg_id"])
        events, _ = await get_recent_events(limit=1, user_id=tg_id)
        last = events[0] if events else None
        last_txt = (
            f"{_fmt_msk(last.get('created_at'))}: <code>{html.escape(str(last.get('action')))}</code>"
            if last
            else "действий нет"
        )
        rows.append(f"• <code>{tg_id}</code> {_plain(u)} с {_fmt_msk(u.get('created_at'))}\n   {last_txt}")
        buttons.append(InlineKeyboardButton(text=str(tg_id), callback_data=f"tg_adm:card:{tg_id}"))
    kb_rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    kb_rows.append([InlineKeyboardButton(text="⬅️ В инструменты", callback_data="tg_admx:tools")])
    await _edit(
        callback,
        (
            f"📉 <b>Не прошли онбординг</b> <i>(всего {len(users)}, показаны последние {len(rows)})</i>\n\n"
            f"{chr(10).join(rows) or '<i>Таких нет</i>'}\n\n"
            f"Нажми ID, чтобы открыть карточку."
        ),
        InlineKeyboardMarkup(inline_keyboard=kb_rows),
    )


# -------------------------------------------------------- воронка/актив ----


def _pct(part: int, whole: int) -> str:
    return f"{part * 100 / whole:.0f}%" if whole else "0%"


@router.callback_query(F.data == "tg_admx:funnel")
async def cb_funnel(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer("⏳ Считаю воронку...")
    text = await _funnel_text()
    await _edit(
        callback,
        text,
        _kb(
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_admx:funnel")],
            [InlineKeyboardButton(text="⬅️ В админку", callback_data="tg_adm:home")],
        ),
    )


async def _funnel_text() -> str:
    users = [u for u in await get_all_users() if u.get("tg_id")]
    total = len(users)
    registered = [u for u in users if u.get("is_registered")]
    payers = [u for u in users if _has_purchase(u)]
    vip = [u for u in users if _is_vip_active(u)]
    linked = [u for u in users if u.get("vk_id")]
    pay_events, _ = await get_recent_events(limit=1000, action_prefix="payment_success", hours=24 * 30)
    payers_30d = {ev.get("user_id") for ev in pay_events}
    revenue_30d = sum(_rub_amount(ev.get("metadata") or {}) for ev in pay_events)
    stars_30d = sum(_stars_amount(ev.get("metadata") or {}) for ev in pay_events)
    pay_24, _ = await get_recent_events(limit=1000, action_prefix="payment_success", hours=24)
    revenue_24h = sum(_rub_amount(ev.get("metadata") or {}) for ev in pay_24)
    stars_24h = sum(_stars_amount(ev.get("metadata") or {}) for ev in pay_24)
    stars_30_str = f" + <b>{stars_30d} ⭐</b>" if stars_30d else ""
    stars_24_str = f" + <b>{stars_24h} ⭐</b>" if stars_24h else ""
    return (
        f"📈 <b>Воронка Telegram</b>\n\n"
        f"1️⃣ Пришли: <b>{total}</b>\n"
        f"2️⃣ Прошли онбординг: <b>{len(registered)}</b> ({_pct(len(registered), total)})\n"
        f"3️⃣ Что-то купили: <b>{len(payers)}</b> ({_pct(len(payers), total)})\n"
        f"4️⃣ Активный VIP: <b>{len(vip)}</b> ({_pct(len(vip), total)})\n\n"
        f"🔗 Привязали VK: <b>{len(linked)}</b>\n"
        f"💳 Платили за 30 дней: <b>{len(payers_30d)}</b> чел., <b>{revenue_30d} ₽</b>{stars_30_str}\n"
        f"💳 Платили за 24 часа: <b>{len(pay_24)}</b> плат., <b>{revenue_24h} ₽</b>{stars_24_str}\n"
        f"❄️ Заморожены: <b>{sum(1 for u in users if (u.get('purchased_sections') or {}).get('admin_blocked'))}</b>"
    )


@router.callback_query(F.data == "tg_admx:activity")
async def cb_activity(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer("⏳ Считаю активность...")
    ev_24, _ = await get_recent_events(limit=1000, action_prefix="tg_", hours=24)
    ev_7d, _ = await get_recent_events(limit=1000, action_prefix="tg_", hours=24 * 7)
    ev_1h, _ = await get_recent_events(limit=1000, action_prefix="tg_", hours=1)
    uid = lambda ev: ev.get("user_id")  # noqa: E731
    text = (
        f"⏱ <b>Активность за окно</b> <i>(не больше 1000 последних событий в окне)</i>\n\n"
        f"• За час: <b>{len(ev_1h)}</b> событий, <b>{len({uid(e) for e in ev_1h})}</b> чел.\n"
        f"• За 24 часа: <b>{len(ev_24)}</b> событий, <b>{len({uid(e) for e in ev_24})}</b> чел.\n"
        f"• За 7 дней: <b>{len(ev_7d)}</b> событий, <b>{len({uid(e) for e in ev_7d})}</b> чел.\n\n"
        f"🆕 Новых за 24ч: <b>{await count_events_since('tg_new_user', hours=24)}</b>\n"
        f"🚨 Ошибок за 24ч: <b>{await count_events_since('tg_error', hours=24)}</b>"
    )
    await _edit(
        callback,
        text,
        _kb(
            [InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_admx:activity")],
            [InlineKeyboardButton(text="⬅️ В админку", callback_data="tg_adm:home")],
        ),
    )


# ------------------------------------------------- сегментная рассылка ----


@router.callback_query(F.data == "tg_admx:bc")
async def cb_bc(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer()
    await set_fsm_state(platform_key("tg", callback.from_user.id), f'{{"step":"{_STEP_BC_TEXT}"}}', ttl=900)
    await _edit(
        callback,
        (
            "🎯 <b>Рассылка по сегменту</b>\n\n"
            "Отправь текст сообщения - затем выберешь, кому его слать."
        ),
        _cancel_kb(),
    )


@router.message(_AdminFsmFilter(_STEP_BC_TEXT))
async def msg_bc_text(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return
    draft = message.text
    await set_fsm_state(
        platform_key("tg", message.from_user.id),
        f'{{"step":"{_STEP_BC_TEXT}_seg","draft":{_json_str(draft)}}}',
        ttl=900,
    )
    users = [u for u in await get_all_users() if u.get("tg_id")]
    counts = {key: sum(1 for u in users if pred(u)) for key, (_, pred) in _SEGMENTS.items()}
    rows = []
    for idx, (key, (label, _)) in enumerate(_SEGMENTS.items()):
        rows.append(
            InlineKeyboardButton(
                text=f"{label} ({counts[key]})",
                callback_data=f"tg_admx:bc_seg:{key}",
            )
        )
    kb_rows = [rows[i : i + 2] for i in range(0, len(rows), 2)]
    kb_rows.append([InlineKeyboardButton(text="❌ Отмена", callback_data="tg_adm:home")])
    await ghost_edit(
        message.bot,
        message.chat.id,
        "🎯 <b>Кому отправить?</b>\n\n" + html.escape(draft[:300]),
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_rows),
    )


def _json_str(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


@router.callback_query(F.data.startswith("tg_admx:bc_seg:"))
async def cb_bc_seg(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return
    if not _is_admin(callback.from_user.id):
        await callback.answer("⛔ Нет доступа.", show_alert=True)
        return
    key = callback.data.removeprefix("tg_admx:bc_seg:")
    state = await _get_admin_fsm(callback.from_user.id)
    draft = state.get("draft") if state.get("step") == f"{_STEP_BC_TEXT}_seg" else None
    if key not in _SEGMENTS or not draft:
        await callback.answer("⚠️ Черновик устарел, начни заново.", show_alert=True)
        return
    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        f'{{"step":"{_STEP_BC_TEXT}_go","seg":"{key}","draft":{_json_str(draft)}}}',
        ttl=900,
    )
    await callback.answer()
    await _edit(
        callback,
        f"🎯 <b>Подтверждение рассылки</b>\n\nСегмент: <b>{html.escape(_SEGMENTS[key][0])}</b>\n\n"
        f"{html.escape(draft[:400])}",
        _kb(
            [InlineKeyboardButton(text="✅ Отправить", callback_data="tg_admx:bc_go")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg_adm:home")],
        ),
    )


@router.callback_query(F.data == "tg_admx:bc_go")
async def cb_bc_go(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    state = await _get_admin_fsm(callback.from_user.id)
    draft = state.get("draft")
    seg = state.get("seg")
    if state.get("step") != f"{_STEP_BC_TEXT}_go" or not draft or seg not in _SEGMENTS:
        await callback.answer("⚠️ Рассылка устарела, начни заново.", show_alert=True)
        return
    lock_key = "tg_adm:seg_broadcast_lock"
    if not await acquire_distributed_lock(lock_key, ttl=600):
        await callback.answer("⏳ Рассылка уже выполняется.", show_alert=True)
        return
    await set_fsm_state(platform_key("tg", callback.from_user.id), "")
    await callback.answer("⏳ Запускаю в фоне...")
    await _edit(callback, "⏳ <b>Сегментная рассылка запущена в фоне...</b>", _back_home_kb())

    bot = callback.bot
    admin_id = callback.from_user.id
    chat_id = callback.message.chat.id
    seg_title = _SEGMENTS[seg][0]
    pred = _SEGMENTS[seg][1]

    async def _run_seg_bc() -> None:
        from aiogram.exceptions import TelegramRetryAfter

        try:
            targets = [int(u["tg_id"]) for u in await get_all_users() if u.get("tg_id") and pred(u)]
            sent = failed = 0
            for uid in targets:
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
                except Exception as e:  # noqa: BLE001
                    failed += 1
                    logger.debug(f"Segment broadcast failed for tg_id={uid}: {e}")
                await asyncio.sleep(0.05)
            logger.info(f"TG Admin {admin_id} segment broadcast '{seg}': sent={sent}, failed={failed}")
            await bot.send_message(
                chat_id=chat_id,
                text=(
                    f"🎯 <b>Рассылка «{html.escape(seg_title)}» завершена</b>\n\n"
                    f"✅ Доставлено: <b>{sent}</b>\n❌ Ошибок: <b>{failed}</b>"
                ),
                reply_markup=_back_home_kb(),
            )
        finally:
            await release_distributed_lock(lock_key)

    asyncio.create_task(_run_seg_bc())


# --------------------------------------------- действия в карточке юзера ----


async def _show_card(callback: CallbackQuery, user: dict, notice: str = "") -> None:
    await _edit(callback, _format_user_card(user, notice=notice), _user_card_kb(user))


@router.callback_query(F.data == "tg_admx:card")
async def cb_card(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer()
    user = await get_user_by_tg(callback.from_user.id)
    if user:
        await _show_card(callback, user, notice="Это твоя карточка")


async def _energy_op(token: str, mode: str, amount: int) -> tuple[bool, str]:
    user = await _resolve_user_by_token(token)
    if not user or not user.get("account_id"):
        return False, "Пользователь не найден"
    lock = f"adm:energy:{token}"
    if not await acquire_distributed_lock(lock, ttl=15):
        return False, "Операция уже выполняется, повтори через пару секунд"
    try:
        if mode == "give":
            ok = await add_energy_by_account(str(user["account_id"]), amount)
        else:
            ok = await spend_user_balance_by_account(str(user["account_id"]), amount) is not None
        return (ok, "ok" if ok else "Не удалось изменить баланс. Проверь логи.")
    finally:
        await release_distributed_lock(lock)


async def _card_action(callback: CallbackQuery, action: str, token: str) -> None:
    user = await _resolve_user_by_token(token)
    if not user or not user.get("account_id"):
        await callback.answer("⚠️ Пользователь не найден.", show_alert=True)
        return
    await callback.answer()
    if action == "block":
        sections = dict(user.get("purchased_sections") or {})
        sections["admin_blocked"] = not sections.get("admin_blocked")
        updated = await update_user_by_account_id(
            str(user["account_id"]), {"purchased_sections": sections}
        )
        notice = "🚫 Аккаунт заморожен" if sections["admin_blocked"] else "☀️ Аккаунт разморожен"
        logger.info(f"TG Admin {callback.from_user.id} block toggle token={token} -> {sections['admin_blocked']}")
    elif action == "unvip":
        updated = await update_user_by_account_id(
            str(user["account_id"]), {"vip_unlimited_expires_at": None}
        )
        notice = "👑 VIP отозван"
        logger.info(f"TG Admin {callback.from_user.id} revoked VIP token={token}")
    else:  # reset_fsm
        if user.get("tg_id"):
            await set_fsm_state(platform_key("tg", int(user["tg_id"])), "")
        updated = await _resolve_user_by_token(token) or user
        notice = "🧹 FSM пользователя сброшен (можно заново пройти шаг)"
    if not updated:
        await _edit(callback, "❌ <b>Не удалось обновить профиль.</b> Проверь логи.", _back_home_kb())
        return
    await _show_card(callback, updated, notice=notice)


@router.callback_query(F.data.startswith("tg_admx:block:"))
@router.callback_query(F.data.startswith("tg_admx:unvip:"))
@router.callback_query(F.data.startswith("tg_admx:reset_fsm:"))
async def cb_card_simple(callback: CallbackQuery) -> None:
    if not await _guard(callback) or not callback.data:
        return
    action, token = callback.data.split(":", 2)[1:]
    await _card_action(callback, action, token)


@router.callback_query(F.data.startswith("tg_admx:note:"))
async def cb_note_prompt(callback: CallbackQuery) -> None:
    if not await _guard(callback) or not callback.data:
        return
    token = callback.data.removeprefix("tg_admx:note:")
    await callback.answer()
    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        json.dumps({"step": _STEP_NOTE, "token": token}),
        ttl=600,
    )
    await _edit(callback, "📝 <b>Заметка о пользователе</b>\n\nОтправь текст:", _cancel_kb())


@router.message(_AdminFsmFilter(_STEP_NOTE))
async def msg_note(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return
    state = await _get_admin_fsm(message.from_user.id)
    token = str(state.get("token") or "")
    await set_fsm_state(platform_key("tg", message.from_user.id), "")
    user = await _resolve_user_by_token(token)
    if not user or not user.get("account_id"):
        await ghost_edit(message.bot, message.chat.id, "⚠️ Пользователь не найден.", reply_markup=_back_home_kb())
        return
    sections = dict(user.get("purchased_sections") or {})
    sections["admin_note"] = message.text[:300]
    updated = await update_user_by_account_id(str(user["account_id"]), {"purchased_sections": sections})
    logger.info(f"TG Admin {message.from_user.id} set note token={token}")
    await _show_card_message(message, updated or user, notice="📝 Заметка сохранена")

@router.message(_AdminFsmFilter(_STEP_GIVE))
async def msg_energy_amount(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return
    state = await _get_admin_fsm(message.from_user.id)
    mode = str(state.get("mode") or "give")
    token = str(state.get("token") or "")
    await set_fsm_state(platform_key("tg", message.from_user.id), "")

    raw = message.text.strip()
    amount = int(raw) if raw.isdigit() else 0
    if not 1 <= amount <= _MAX_GIVE:
        await ghost_edit(
            message.bot,
            message.chat.id,
            f"⚠️ Нужно целое число от 1 до {_MAX_GIVE}. Нажми «Начислить» или «Списать» ещё раз.",
            reply_markup=_back_home_kb(),
        )
        return
    ok, result = await _energy_op(token, mode, amount)
    user = await _resolve_user_by_token(token)
    if not ok or not user:
        await ghost_edit(message.bot, message.chat.id, f"❌ {result}", reply_markup=_back_home_kb())
        return
    logger.info(f"TG Admin {message.from_user.id} {mode} {amount} energy token={token}")
    sign = "+" if mode == "give" else "-"
    await _show_card_message(message, user, notice=f"✅ Баланс изменён на <b>{sign}{amount} ✨</b>")


async def _show_card_message(message: Message, user: dict, notice: str = "") -> None:
    """Карточка юзера как ответ на сообщение (не callback)."""
    await ghost_edit(
        message.bot,
        message.chat.id,
        _format_user_card(user, notice=notice),
        reply_markup=_user_card_kb(user),
    )


@router.message(Command("user"))
async def cmd_user(message: Message, command: CommandObject) -> None:
    if not message.from_user or not message.bot or not _is_admin(message.from_user.id):
        return
    raw = (command.args or "").strip()
    user = await _resolve_user_by_token(raw) if raw else await get_user_by_tg(message.from_user.id)
    if not user:
        await message.answer(f"⚠️ Пользователь <code>{html.escape(raw[:32])}</code> не найден.")
        return
    await set_fsm_state(platform_key("tg", message.from_user.id), "")
    await _show_card_message(message, user)


@router.message(Command("funnel"))
async def cmd_funnel(message: Message) -> None:
    if not message.from_user or not message.bot or not _is_admin(message.from_user.id):
        return
    await ghost_edit(message.bot, message.chat.id, await _funnel_text(), reply_markup=_back_home_kb())


@router.message(Command("id"))
async def cmd_id(message: Message) -> None:
    if not message.from_user or not message.bot:
        return
    if _is_admin(message.from_user.id):
        await message.answer(
            f"Твой TG ID: <code>{message.from_user.id}</code>\n"
            f"Админ-доступ: ✅ есть"
        )
    else:
        await message.answer(f"Твой TG ID: <code>{message.from_user.id}</code>")


@router.callback_query(F.data.startswith("tg_admx:give:") | F.data.startswith("tg_admx:take:"))
async def cb_energy_prompt(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    mode, token = callback.data.split(":", 2)[1:]
    await callback.answer()
    await set_fsm_state(
        platform_key("tg", callback.from_user.id),
        f'{{"step":"{_STEP_GIVE}","mode":"{mode}","token":"{token}"}}',
        ttl=600,
    )
    title = "Начислить энергию" if mode == "give" else "Списать энергию"
    await _edit(callback, f"⚡ <b>{title}</b>\n\nОтправь целое число от 1 до {_MAX_GIVE}:", _cancel_kb())


# ------------------------------------ чистка неактивных и Новый год 2027 ----


async def _render_cleanup_panel(callback: CallbackQuery) -> None:
    from database import find_inactive_users_for_cleanup
    from modules.campaigns import INACTIVE_CLEANUP_CONFIG_KEY, cleanup_start_label

    users = await get_all_users()
    to_delete, protected = find_inactive_users_for_cleanup(users or [], days=7)
    enabled = (await get_system_config(INACTIVE_CLEANUP_CONFIG_KEY, default="1")) == "1"
    start_label = cleanup_start_label()

    text = (
        "🧹 <b>Чистка пустых неактивных профилей (&gt;7 дн.)</b>\n\n"
        f"👥 Всего в базе: <b>{len(users or [])}</b>\n"
        f"🗑 Пустые/неиспользованные &gt;7 дн. (к удалению): <b>{len(to_delete)}</b>\n"
        f"🛡 Защищено (админы, VIP, платившие, с картами): <b>{len(protected)}</b>\n\n"
        f"⚙️ Авточистка: <b>{'🟢 ВКЛ' if enabled else '🔴 ВЫКЛ'}</b>\n"
        f"📅 Старт авточистки: <b>{html.escape(start_label)}</b> (после праздников, 06:00 МСК)"
    )
    kb = _kb(
        [InlineKeyboardButton(text="⚠️ Предупредить кандидатов (адресно)", callback_data="tg_admx:cleanup_warn")],
        [
            InlineKeyboardButton(
                text="🔴 Выключить авточистку" if enabled else "🟢 Включить авточистку",
                callback_data="tg_admx:cleanup_toggle",
            ),
            InlineKeyboardButton(text="🧹 Очистить сейчас", callback_data="tg_admx:cleanup_run"),
        ],
        [InlineKeyboardButton(text="⬅️ К инструментам", callback_data="tg_admx:tools")],
    )
    await _edit(callback, text, kb)


@router.callback_query(F.data == "tg_admx:cleanup")
async def cb_cleanup_panel(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    await callback.answer()
    await _render_cleanup_panel(callback)


@router.callback_query(F.data == "tg_admx:cleanup_toggle")
async def cb_cleanup_toggle(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    from bots.tg.scheduler import INACTIVE_CLEANUP_CONFIG_KEY

    was_enabled = (await get_system_config(INACTIVE_CLEANUP_CONFIG_KEY, default="1")) == "1"
    await set_system_config(INACTIVE_CLEANUP_CONFIG_KEY, "0" if was_enabled else "1")
    await callback.answer("🔴 Авточистка выключена" if was_enabled else "🟢 Авточистка включена")
    await _render_cleanup_panel(callback)


@router.callback_query(F.data == "tg_admx:cleanup_warn")
async def cb_cleanup_warn_preview(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    from bots.tg.scheduler import INACTIVE_WARNING_TEXT_TG

    await callback.answer()
    kb = _kb(
        [InlineKeyboardButton(text="✅ Отправить всем в TG", callback_data="tg_admx:cleanup_warn_go")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="tg_admx:cleanup")],
    )
    await _edit(
        callback,
        f"📢 <b>Предпросмотр предупреждения о чистке</b>\n\n"
        f"{INACTIVE_WARNING_TEXT_TG}\n\n"
        f"<i>К сообщению прикреплены кнопки «✨ Остаться в АНТИ-ТАР» и «🃏 Вытянуть Карту дня».</i>",
        kb,
    )


@router.callback_query(F.data == "tg_admx:cleanup_warn_go")
async def cb_cleanup_warn_go(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    from bots.tg.scheduler import send_cleanup_warning_broadcast_tg

    lock_key = "tg_adm:cleanup_warn_lock"
    if not await acquire_distributed_lock(lock_key, ttl=300):
        await callback.answer("⏳ Рассылка уже выполняется.", show_alert=True)
        return

    await callback.answer("⏳ Запускаю адресную рассылку...")
    await _edit(
        callback,
        "⏳ <b>Адресная рассылка предупреждения кандидатам запущена...</b>\nОтчёт придёт по завершении.",
        _back_home_kb(),
    )

    bot = callback.bot
    chat_id = callback.message.chat.id

    async def _run() -> None:
        try:
            res = await send_cleanup_warning_broadcast_tg(bot, force=True)
            await bot.send_message(
                chat_id=chat_id,
                text=(
                    "⚠️ <b>Адресное предупреждение о чистке завершено</b>\n\n"
                    f"✅ Доставлено: <b>{res['sent']}/{res['total']}</b>\n"
                    f"❌ Ошибок: <b>{res['failed']}</b>"
                ),
                reply_markup=_back_home_kb(),
            )
        finally:
            await release_distributed_lock(lock_key)

    asyncio.create_task(_run())


@router.callback_query(F.data == "tg_admx:cleanup_run")
async def cb_cleanup_run_confirm(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    from database import find_inactive_users_for_cleanup

    users = await get_all_users()
    to_delete, protected = find_inactive_users_for_cleanup(users or [], days=7)
    await callback.answer()
    kb = _kb(
        [InlineKeyboardButton(text=f"🗑 Да, удалить {len(to_delete)} аккаунтов", callback_data="tg_admx:cleanup_run_go")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="tg_admx:cleanup")],
    )
    await _edit(
        callback,
        f"⚠️ <b>Подтверждение полной очистки</b>\n\n"
        f"Будет безвозвратно удалено из таблицы: <b>{len(to_delete)}</b> неактивных (&gt;7 дн.) аккаунтов.\n"
        f"🛡 Защищено (админы / активный VIP): <b>{len(protected)}</b>.\n\n"
        f"Продолжить?",
        kb,
    )


@router.callback_query(F.data == "tg_admx:cleanup_run_go")
async def cb_cleanup_run_go(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    from bots.tg.scheduler import run_inactive_users_cleanup

    await callback.answer("⏳ Запускаю чистку...")
    report = await run_inactive_users_cleanup(bot=None, force=True)
    await _edit(
        callback,
        "🧹 <b>Чистка неактивных завершена</b>\n\n"
        f"🗑 Удалено: <b>{report['deleted']}</b>\n"
        f"🛡 Защищено: <b>{report['protected']}</b>\n"
        f"⚠️ Ошибок: <b>{report['failed']}</b>",
        _kb([InlineKeyboardButton(text="⬅️ Назад", callback_data="tg_admx:cleanup")]),
    )


@router.callback_query(F.data == "tg_admx:ny2027")
async def cb_ny2027_preview(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    from bots.tg.scheduler import NY2027_GIFT_AMOUNT, NY2027_GREETING_TEXT_TG

    await callback.answer()
    kb = _kb(
        [InlineKeyboardButton(text="🎄 Отправить поздравление всем в TG", callback_data="tg_admx:ny2027_go")],
        [InlineKeyboardButton(text="⬅️ К инструментам", callback_data="tg_admx:tools")],
    )
    await _edit(
        callback,
        f"🎄 <b>Предпросмотр новогодней рассылки 2027</b>\n\n"
        f"{NY2027_GREETING_TEXT_TG}\n\n"
        f"<i>Кнопка: «🎁 Забрать {NY2027_GIFT_AMOUNT} ✨ энергии» (единоразово на аккаунт).</i>\n"
        f"<i>Также рассылка автоматически запланирована на 30.12.2026 в 12:00 МСК (если не отправить раньше вручную).</i>",
        kb,
    )


@router.callback_query(F.data == "tg_admx:ny2027_go")
async def cb_ny2027_go(callback: CallbackQuery) -> None:
    if not await _guard(callback):
        return
    from bots.tg.scheduler import send_ny2027_gift_broadcast_tg

    lock_key = "tg_adm:ny2027_lock"
    if not await acquire_distributed_lock(lock_key, ttl=300):
        await callback.answer("⏳ Новогодняя рассылка уже выполняется.", show_alert=True)
        return

    await callback.answer("🎄 Запускаю новогоднюю рассылку...")
    await _edit(
        callback,
        "🎄 <b>Новогодняя рассылка (+2027 ✨) запущена...</b>\nОтчёт придёт по завершении.",
        _back_home_kb(),
    )

    bot = callback.bot
    chat_id = callback.message.chat.id

    async def _run() -> None:
        try:
            res = await send_ny2027_gift_broadcast_tg(bot, force=True)
            await bot.send_message(
                chat_id=chat_id,
                text=(
                    "🎄 <b>Новогодняя рассылка (+2027 ✨) завершена</b>\n\n"
                    f"✅ Доставлено: <b>{res['sent']}/{res['total']}</b>\n"
                    f"❌ Ошибок: <b>{res['failed']}</b>"
                ),
                reply_markup=_back_home_kb(),
            )
        finally:
            await release_distributed_lock(lock_key)

    asyncio.create_task(_run())
