"""Раздел Instagram в Telegram-админке: живой дашборд и настройки автоответчика."""

import html
import os

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from bots.tg.ig_responder import (
    CAROUSEL_QUEUE,
    PERSONA_MODES,
    STORY_PACK,
    fetch_ig_dashboard,
    get_ig_settings,
    poll_instagram_comments,
    publish_next_carousel_post,
    publish_next_scheduled_story,
    set_ig_setting,
)
from bots.tg.ui import ghost_edit

router = Router(name="admin_ig")

_PERSONA_LABELS = {
    "auto": "Авто (по теме)",
    "fluffy": "Демон Флаффи",
    "rasputin": "Григорий Распутин",
    "olesya": "Олеся Ивонченко",
}


def _is_admin(tg_id: int) -> bool:
    raw = os.getenv("TG_ADMIN_ID") or os.getenv("ADMIN_ID") or ""
    admin_ids = {item.strip() for item in raw.split(",") if item.strip()}
    return str(tg_id) in admin_ids


def _ig_kb(cfg: dict) -> InlineKeyboardMarkup:
    auto_label = "🟢 Автоответы: ВКЛ" if cfg["enabled"] else "🔴 Автоответы: ВЫКЛ"
    dm_label = "🟢 Авто-Директ: ВКЛ" if cfg["dm_enabled"] else "🔴 Авто-Директ: ВЫКЛ"
    stories_label = "🟢 Авто-сторис (10:00): ВКЛ" if cfg["stories_auto"] else "🔴 Авто-сторис: ВЫКЛ"
    persona_label = f"🎭 Стиль: {_PERSONA_LABELS.get(cfg['persona'], cfg['persona'])}"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=auto_label, callback_data="tg_adm:ig_toggle_auto"),
                InlineKeyboardButton(text=dm_label, callback_data="tg_adm:ig_toggle_dm"),
            ],
            [
                InlineKeyboardButton(text=stories_label, callback_data="tg_adm:ig_toggle_stories"),
                InlineKeyboardButton(text=persona_label, callback_data="tg_adm:ig_cycle_persona"),
            ],
            [
                InlineKeyboardButton(text="📤 Выложить сторис", callback_data="tg_adm:ig_post_story"),
                InlineKeyboardButton(text="🖼 Выложить карусель", callback_data="tg_adm:ig_post_carousel"),
            ],
            [
                InlineKeyboardButton(text="⚡ Проверить комменты", callback_data="tg_adm:ig_run_now"),
                InlineKeyboardButton(text="🔄 Обновить", callback_data="tg_adm:ig"),
            ],
            [
                InlineKeyboardButton(text="⬅️ В админ-панель", callback_data="tg_adm:home"),
            ],
        ]
    )


async def _render_ig_dashboard(call: CallbackQuery) -> None:
    if not call.message or not call.bot:
        return
    cfg = await get_ig_settings()
    data = await fetch_ig_dashboard()

    lines = ["📸 <b>Instagram • Управление @antitar.ru</b>\n"]
    if data.get("ok"):
        p = data["profile"]
        lines.append(
            f"👤 <b>@{html.escape(p.get('username', 'antitar.ru'))}</b>\n"
            f"👥 Подписчики: <b>{p.get('followers_count', 0)}</b>  |  🎬 Постов: <b>{p.get('media_count', 0)}</b>"
        )
        lines.append(
            f"🤖 Авто-ответов: <b>{cfg['replies_total']}</b>  |  ✉️ DM отправлено: <b>{cfg['dms_total']}</b>\n"
        )
        media = data.get("media") or []
        if media:
            lines.append("<b>Последние Reels:</b>")
            for m in media[:5]:
                cap = html.escape((m.get("caption") or "Без описания").replace("\n", " ")[:36])
                views = m.get("views")
                reach = m.get("reach")
                stats = f"❤️ {m.get('like_count', 0)} · 💬 {m.get('comments_count', 0)}"
                if views is not None:
                    stats += f" · 👁 {views}"
                elif reach is not None:
                    stats += f" · 📡 {reach}"
                lines.append(f"• {cap}…\n  {stats}")
    else:
        lines.append(f"⚠️ <i>{html.escape(data.get('error', 'Ошибка подключения'))}</i>")

    idx = cfg["story_idx"]
    next_story = STORY_PACK[idx][1] if idx < len(STORY_PACK) else "Очередь завершена"
    pidx = cfg["post_idx"]
    next_post = f"{CAROUSEL_QUEUE[pidx]['title']} ({CAROUSEL_QUEUE[pidx]['publish_after']} 14:00 МСК)" if pidx < len(CAROUSEL_QUEUE) else "Очередь завершена"
    lines.append(
        f"\n⚙️ <b>Настройки (без расхода Gemini):</b>\n"
        f"• Автоответчик (раз в 5 мин): <b>{'ВКЛ' if cfg['enabled'] else 'ВЫКЛ'}</b>\n"
        f"• Авто-Директ по триггерам: <b>{'ВКЛ' if cfg['dm_enabled'] else 'ВЫКЛ'}</b>\n"
        f"• Авто-сторис (10:00 МСК): <b>{'ВКЛ' if cfg['stories_auto'] else 'ВЫКЛ'}</b>\n"
        f"• Очередь сторис: <b>{idx}/{len(STORY_PACK)}</b> (след.: <i>{html.escape(next_story)}</i>)\n"
        f"• Отложенный пост: <b>{pidx}/{len(CAROUSEL_QUEUE)}</b> (<i>{html.escape(next_post)}</i>)\n"
        f"• Отложенные Reels: <b>Эпизод 06 (вс 13.12 13:00), Эпизод 08 (пн 14.12 10:00), Эпизод 07 (пн 14.12 19:00)</b>\n"
        f"• Персонаж ответов: <b>{_PERSONA_LABELS.get(cfg['persona'], cfg['persona'])}</b>"
    )

    await ghost_edit(
        call.bot,
        call.message.chat.id,
        "\n".join(lines),
        reply_markup=_ig_kb(cfg),
        message_id=call.message.message_id,
    )


@router.callback_query(F.data == "tg_adm:ig")
async def cb_ig_dashboard(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    await call.answer()
    await _render_ig_dashboard(call)


@router.callback_query(F.data == "tg_adm:ig_toggle_auto")
async def cb_ig_toggle_auto(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    cfg = await get_ig_settings()
    new_val = "0" if cfg["enabled"] else "1"
    await set_ig_setting("enabled", new_val)
    await call.answer("Автоответчик включён" if new_val == "1" else "Автоответчик выключен")
    await _render_ig_dashboard(call)


@router.callback_query(F.data == "tg_adm:ig_toggle_dm")
async def cb_ig_toggle_dm(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    cfg = await get_ig_settings()
    new_val = "0" if cfg["dm_enabled"] else "1"
    await set_ig_setting("dm_enabled", new_val)
    await call.answer("Авто-Директ включён" if new_val == "1" else "Авто-Директ выключен")
    await _render_ig_dashboard(call)


@router.callback_query(F.data == "tg_adm:ig_cycle_persona")
async def cb_ig_cycle_persona(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    cfg = await get_ig_settings()
    idx = PERSONA_MODES.index(cfg["persona"]) if cfg["persona"] in PERSONA_MODES else 0
    next_mode = PERSONA_MODES[(idx + 1) % len(PERSONA_MODES)]
    await set_ig_setting("persona", next_mode)
    await call.answer(f"Стиль: {_PERSONA_LABELS[next_mode]}")
    await _render_ig_dashboard(call)


@router.callback_query(F.data == "tg_adm:ig_run_now")
async def cb_ig_run_now(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    count = await poll_instagram_comments(force=True)
    await call.answer(f"Проверено! Новых ответов: {count}", show_alert=True)
    await _render_ig_dashboard(call)


@router.callback_query(F.data == "tg_adm:ig_toggle_stories")
async def cb_ig_toggle_stories(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    cfg = await get_ig_settings()
    new_val = "0" if cfg["stories_auto"] else "1"
    await set_ig_setting("stories_auto", new_val)
    await call.answer("Авто-сторис включены" if new_val == "1" else "Авто-сторис выключены")
    await _render_ig_dashboard(call)


@router.callback_query(F.data == "tg_adm:ig_post_story")
async def cb_ig_post_story(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    res = await publish_next_scheduled_story(force=True)
    if res.get("ok"):
        await call.answer(f"Опубликовано [{res['index']}/{res['total']}]: {res['title']}", show_alert=True)
    else:
        await call.answer(f"Не вышло: {res.get('error', 'ошибка')[:120]}", show_alert=True)
    await _render_ig_dashboard(call)


@router.callback_query(F.data == "tg_adm:ig_post_carousel")
async def cb_ig_post_carousel(call: CallbackQuery) -> None:
    if not call.from_user or not _is_admin(call.from_user.id):
        await call.answer("Нет доступа.", show_alert=True)
        return
    res = await publish_next_carousel_post(force=True)
    if res.get("ok"):
        await call.answer(f"Карусель опубликована: {res['title']}", show_alert=True)
    else:
        await call.answer(f"Не вышло: {res.get('error', 'ошибка')[:120]}", show_alert=True)
    await _render_ig_dashboard(call)
