"""Зал пророков (скины ИИ-персонажей) и Гримуар (коллекция карт Таро) в Telegram."""

import html
import os

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from bots.tg.keyboards import back_to_menu_kb
from bots.tg.pdf_helper import get_consts_module
from bots.tg.ui import ghost_edit, resolve_asset_path
from cache import acquire_distributed_lock, release_distributed_lock
from cards_data import get_card_data, get_tarot_db
from database import add_energy_by_account, get_user_by_tg, spend_user_balance_by_account, update_tg_user
from prompts.personas import SKIN_MAP

router = Router(name="skins_grimoire")

SKIN_UNLOCK_COST = 500
_FREE_SKINS = {"olesya", "sheps_alex", "messing"}
_GRIMOIRE_PAGE_SIZE = 8


def _owned_skins(user: dict) -> set[str]:
    return set(user.get("purchased_skins") or []) | _FREE_SKINS


def _skin_label(skin_key: str) -> str:
    try:
        consts = get_consts_module()
        return consts.SKIN_DISPLAY_NAMES.get(skin_key, skin_key)
    except Exception:
        return skin_key


def _skin_desc(skin_key: str) -> str:
    try:
        consts = get_consts_module()
        raw = consts.CHARACTER_DESCRIPTIONS.get(skin_key, "")
        if isinstance(raw, dict):
            parts = [raw.get("concept"), raw.get("style"), raw.get("effect")]
            return "\n\n".join(str(p) for p in parts if p)
        return str(raw or "")
    except Exception:
        return ""


def _skin_photo(skin_key: str) -> str | None:
    try:
        consts = get_consts_module()
        rel = consts.SKIN_VISUALS.get(skin_key)
        return resolve_asset_path(rel)
    except Exception:
        return None


@router.callback_query(F.data == "tg:skins")
async def cb_skins_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    user = await get_user_by_tg(callback.from_user.id, strict=True)
    if not user:
        return

    active = user.get("active_skin") or "olesya"
    purchased = _owned_skins(user)

    rows = []
    for skin_key in SKIN_MAP.keys():
        name = _skin_label(skin_key)
        if skin_key == active:
            badge = "✅"
        elif skin_key in purchased:
            badge = "✨"
        else:
            badge = f"🔒 {SKIN_UNLOCK_COST}✨"
        rows.append(
            [InlineKeyboardButton(text=f"{badge} {name}", callback_data=f"tg:skin_view:{skin_key}")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🎭 <b>Зал пророков</b>\n\n"
        f"Сейчас тебя ведёт: <b>{html.escape(_skin_label(active))}</b>\n"
        f"✅ — активен  |  ✨ — открыт  |  🔒 — закрыт\n\n"
        f"Выбери проводника, чтобы посмотреть описание, активировать или открыть:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        photo_path=resolve_asset_path("uslugi/VIPTOP.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:skin_view:"))
async def cb_skin_view(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    skin_key = (callback.data or "").split(":", 2)[-1]
    if skin_key not in SKIN_MAP:
        return

    user = await get_user_by_tg(callback.from_user.id, strict=True)
    if not user:
        return

    active = user.get("active_skin") or "olesya"
    purchased = _owned_skins(user)
    balance = int(user.get("balance") or 0)

    buttons = []
    if skin_key == active:
        buttons.append([InlineKeyboardButton(text="✅ Уже активен", callback_data="tg:skins")])
    elif skin_key in purchased:
        buttons.append([InlineKeyboardButton(text="✨ Выбрать проводника", callback_data=f"tg:skin_use:{skin_key}")])
    elif balance >= SKIN_UNLOCK_COST:
        buttons.append(
            [InlineKeyboardButton(text=f"🔓 Открыть за {SKIN_UNLOCK_COST} ✨", callback_data=f"tg:skin_buy:{skin_key}")]
        )
    else:
        buttons.append([InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")])
    buttons.append([InlineKeyboardButton(text="⬅️ К списку проводников", callback_data="tg:skins")])

    desc = html.escape(_skin_desc(skin_key) or "Уникальный стиль ИИ-проводника.")
    text = (
        f"🎭 <b>{html.escape(_skin_label(skin_key))}</b>\n\n"
        f"{desc}\n\n"
        f"⚡ Твой баланс: <b>{balance} ✨</b>"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        photo_path=_skin_photo(skin_key),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:skin_use:"))
async def cb_skin_use(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    skin_key = (callback.data or "").split(":", 2)[-1]
    user = await get_user_by_tg(callback.from_user.id, strict=True)
    if not user:
        await callback.answer()
        return

    purchased = _owned_skins(user)
    if skin_key not in purchased:
        await callback.answer("Сначала открой этого проводника!", show_alert=True)
        return

    await update_tg_user(callback.from_user.id, {"active_skin": skin_key})
    await callback.answer(f"Проводник {_skin_label(skin_key)} активирован ✨")
    await cb_skins_menu(callback)


@router.callback_query(F.data.startswith("tg:skin_buy:"))
async def cb_skin_buy(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    skin_key = (callback.data or "").split(":", 2)[-1]
    if skin_key not in SKIN_MAP:
        await callback.answer()
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    account_id = str(user["account_id"])
    purchased = list(user.get("purchased_skins") or ["olesya"])
    if skin_key in purchased:
        await update_tg_user(tg_id, {"active_skin": skin_key})
        await callback.answer("Уже открыт, активирован ✨")
        await cb_skins_menu(callback)
        return

    lock_key = f"skin_buy:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        await callback.answer("Подожди секунду…")
        return

    try:
        new_balance = await spend_user_balance_by_account(account_id, SKIN_UNLOCK_COST)
        if new_balance is None:
            await callback.answer("Недостаточно энергии!", show_alert=True)
            return

        purchased.append(skin_key)
        updated = await update_tg_user(
            tg_id,
            {
                "purchased_skins": purchased,
                "active_skin": skin_key,
                "used_skins_count": len(purchased),
            },
        )
        if not updated:
            await add_energy_by_account(account_id, SKIN_UNLOCK_COST)
            await callback.answer("Ошибка сохранения, энергия возвращена", show_alert=True)
            return

        await callback.answer(f"Открыт и активирован: {_skin_label(skin_key)} ✨")
        await cb_skins_menu(callback)
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:grimoire")
@router.callback_query(F.data.startswith("tg:grimoire_page:"))
async def cb_grimoire(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    page = 0
    if callback.data and callback.data.startswith("tg:grimoire_page:"):
        try:
            page = max(0, int(callback.data.split(":")[-1]))
        except ValueError:
            page = 0

    user = await get_user_by_tg(callback.from_user.id)
    unlocked = (user or {}).get("unlocked_cards") or {}
    if not unlocked:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "📖 <b>Твой Гримуар пока пуст</b>\n\n"
            "Открывай «Карту дня» и делай расклады Таро — каждая выпавшая карта сохранится здесь навсегда.",
            reply_markup=back_to_menu_kb(),
            photo_path=resolve_asset_path("uslugi/grimoire.jpeg"),
            message_id=callback.message.message_id,
        )
        return

    db = get_tarot_db()
    card_ids = sorted(unlocked.keys(), key=lambda x: int(x) if str(x).isdigit() else 999)
    total = len(card_ids)
    total_pages = max(1, (total + _GRIMOIRE_PAGE_SIZE - 1) // _GRIMOIRE_PAGE_SIZE)
    page = min(page, total_pages - 1)

    chunk = card_ids[page * _GRIMOIRE_PAGE_SIZE : (page + 1) * _GRIMOIRE_PAGE_SIZE]
    rows = []
    for cid in chunk:
        cdata = get_card_data(cid)
        cname = cdata.get("name") or f"Аркан #{cid}"
        cnt = unlocked.get(cid)
        suffix = f" (×{cnt})" if isinstance(cnt, int) and cnt > 1 else ""
        rows.append(
            [InlineKeyboardButton(text=f"🃏 {cname}{suffix}", callback_data=f"tg:grimoire_card:{cid}")]
        )

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"tg:grimoire_page:{page - 1}"))
    if page < total_pages - 1:
        nav.append(InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"tg:grimoire_page:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"📖 <b>Твой Гримуар</b> (открыто {total} из {len(db) or 78})\n"
        f"Страница {page + 1}/{total_pages}. Выбери карту для просмотра:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        photo_path=resolve_asset_path("uslugi/grimoire.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:grimoire_card:"))
async def cb_grimoire_card(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    cid = (callback.data or "").split(":", 2)[-1]
    cdata = get_card_data(cid)
    cname = html.escape(cdata.get("name") or f"Аркан #{cid}")
    meaning = html.escape(
        cdata.get("meaning")
        or cdata.get("description")
        or "Сакральный аркан колоды АНТИ-ТАР."
    )
    if len(meaning) > 850:
        meaning = meaning[:850] + "…"

    photo = f"cards/{cid}.jpeg"
    if not os.path.exists(photo):
        photo = None

    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ Назад в Гримуар", callback_data="tg:grimoire")]]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🃏 <b>{cname}</b>\n\n{meaning}",
        reply_markup=kb,
        photo_path=photo,
        message_id=callback.message.message_id,
    )
