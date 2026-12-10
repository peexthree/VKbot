"""Зал пророков (скины ИИ-персонажей) и Гримуар (коллекция карт Таро) в Telegram."""

import datetime
import html
import os
import secrets

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from bots.tg.keyboards import back_to_menu_kb, build_tma_url
from bots.tg.pdf_helper import get_consts_module
from bots.tg.profile_utils import calculate_rank
from bots.tg.ui import ghost_edit, resolve_asset_path
from cache import acquire_distributed_lock, release_distributed_lock
from cards_data import get_card_data, get_tarot_db
from database import add_energy_by_account, get_user_by_tg, spend_user_balance_by_account, update_tg_user
from prompts.personas import SKIN_MAP

router = Router(name="skins_grimoire")

SKIN_UNLOCK_COST = 1500  # единый прайс с VK (спринт 2026-12)
_FREE_SKINS = {"olesya", "sheps_alex", "messing"}
_QUEST_SKINS = {
    "fluffy",
    "vanga",
    "ai_mom",
    "honest_oracle",
    "saint_germain",
    "pythia",
    "freud",
    "jack_sparrow",
    "cleopatra",
    "anubis",
}
_GRIMOIRE_PAGE_SIZE = 8


def get_skin_category(skin_key: str) -> str:
    """Возвращает категорию проводника: free, quest или premium."""
    if skin_key in _FREE_SKINS:
        return "free"
    if skin_key in _QUEST_SKINS:
        return "quest"
    return "premium"


def _owned_skins(user: dict) -> set[str]:
    return set(user.get("purchased_skins") or []) | _FREE_SKINS


def _readings_history(user: dict) -> list[dict]:
    raw = (user or {}).get("readings_history") or []
    if not isinstance(raw, list):
        return []
    return [h for h in raw if isinstance(h, dict)]


def _counted_skins_count(user: dict) -> int:
    """Сколько проводников юзер когда-либо активировал (семантика VK для cleopatra):
    список counted_skins в purchased_sections, фолбэк - поле used_skins_count."""
    sections = (user or {}).get("purchased_sections") or {}
    counted = sections.get("counted_skins") if isinstance(sections, dict) else None
    if isinstance(counted, list):
        return len(counted)
    try:
        return int((user or {}).get("used_skins_count") or 0)
    except (TypeError, ValueError):
        return 0


def _with_counted_skin(user: dict, skin_key: str) -> dict:
    """Updates для активации скина: counted_skins + used_skins_count по-VK.

    Раньше TG/TMA писали used_skins_count = len(purchased_skins), затирая
    VK-семантику «когда-либо активированные» и ломая cleopatra на связанном
    аккаунте. Теперь счётчик растёт только при первой активации каждого скина
    во всех путях: TG-бот, TMA и покупка, и клейм."""
    sections = dict((user or {}).get("purchased_sections") or {})
    counted = sections.get("counted_skins")
    counted = list(counted) if isinstance(counted, list) else []
    if skin_key not in counted:
        counted.append(skin_key)
    sections["counted_skins"] = counted
    return {"purchased_sections": sections, "used_skins_count": len(counted)}


def _activate_skin_updates(user: dict, skin_key: str, extra: dict | None = None) -> dict:
    """Единый update активации скина во всех TG/TMA путях: active + counted по-VK."""
    updates = {"active_skin": skin_key}
    updates.update(_with_counted_skin(user, skin_key))
    if extra:
        updates.update(extra)
    return updates


def _progress_bar(current: int, total: int) -> str:
    if total <= 0:
        return "░░░░░░░░░░ 0%"
    percent = min(100, int((current / total) * 100))
    filled = min(10, int(percent / 10))
    bar = "▒" * filled + "░" * (10 - filled)
    return f"{bar} {percent}%"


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


def _get_skin_quest_progress(user: dict, skin_key: str) -> tuple[bool, str]:
    """Возвращает (выполнен_ли_квест, текст_прогресса_с_прогресс_баром)."""
    if skin_key == "fluffy":
        curr = int(user.get("active_referrals_count") or 0)
        total = 5
        return curr >= total, f"Пригласи {total} активных друзей: [{curr}/{total}]\n{_progress_bar(curr, total)}"

    if skin_key == "vanga":
        curr = int(user.get("visit_streak") or 0)
        total = 7
        return curr >= total, f"Заходи {total} дней подряд без пропусков: [{curr}/{total}]\n{_progress_bar(curr, total)}"

    if skin_key == "ai_mom":
        # VK-правда: авто-анлок по длине readings_history >= 30; счётчик
        # rituals_count - дисплейный эквивалент VK-текстов, берём максимум
        history = _readings_history(user)
        curr = max(int(user.get("rituals_count") or 0), len(history))
        total = 30
        return curr >= total, f"Соверши {total} ритуалов или разборов: [{curr}/{total}]\n{_progress_bar(curr, total)}"

    if skin_key == "honest_oracle":
        raw_tags = user.get("tags") or []
        tags = set(raw_tags) if isinstance(raw_tags, (list, tuple, set)) else set()
        has_crisis = "выход-из-кризиса" in tags
        has_freedom = "свобода" in tags
        curr = int(has_crisis) + int(has_freedom)
        text = (
            f"Собери комбо тегов:\n"
            f"• выход-из-кризиса: {'✅' if has_crisis else '⬜'}\n"
            f"• свобода: {'✅' if has_freedom else '⬜'}\n"
            f"{_progress_bar(curr, 2)}"
        )
        return has_crisis and has_freedom, text

    if skin_key == "saint_germain":
        active = _is_vip_active(user)
        status = "✅ активна" if active else "🔒 не активна"
        return active, f"Путь алхимика: активная VIP-подписка ({status})\n{_progress_bar(1 if active else 0, 1)}"

    if skin_key == "pythia":
        # VK-правда: авто-анлок по числу dream-записей в истории >= 10
        history = _readings_history(user)
        dream_hist = sum(1 for h in history if h.get("section") == "dream")
        curr = max(int(user.get("dreams_analyzed_count") or 0), dream_hist)
        total = 10
        return curr >= total, f"Сделай {total} разборов в Соннике: [{curr}/{total}]\n{_progress_bar(curr, total)}"

    if skin_key == "freud":
        # VK-правда: авто-анлок по уникальным partner_name в synastry-истории >= 3
        history = _readings_history(user)
        partners = {
            h.get("partner_name")
            for h in history
            if h.get("section") == "synastry" and h.get("partner_name")
        }
        curr = max(int(user.get("compatibility_partners_count") or 0), len(partners))
        total = 3
        return curr >= total, f"Проверь совместимость с {total} партнёрами: [{curr}/{total}]\n{_progress_bar(curr, total)}"

    if skin_key == "jack_sparrow":
        # VK-правда (решение владельца): Джек открывается постом расклада на
        # стене VK (share_click в VK-боте пишет скин в purchased_skins).
        # TG-условие «15 карт» отменено - прогресс бинарный по факту покупки скина.
        owned = "jack_sparrow" in (user.get("purchased_skins") or [])
        curr = 1 if owned else 0
        text = (
            "Поделись раскладом на стене VK - кнопка «Поделиться» в VK-боте: [0/1]\n"
            if not owned
            else "Уже открыт постом в VK ✅\n"
        ) + _progress_bar(curr, 1)
        return owned, text

    if skin_key == "cleopatra":
        # VK-правда: профиль заполнен (дата+город) И >= 3 когда-либо
        # активированных проводника (used_skins_count/counted_skins, не len(purchased))
        profile_filled = bool(user.get("birth_date")) and bool(user.get("birth_city"))
        activated_count = _counted_skins_count(user)
        curr = int(profile_filled) + min(activated_count, 3)
        text = (
            f"Профиль: {'✅ заполнен' if profile_filled else '⬜ не заполнен'}\n"
            f"Активировано проводников: [{activated_count}/3]\n"
            f"{_progress_bar(curr, 4)}"
        )
        return profile_filled and activated_count >= 3, text

    if skin_key == "anubis":
        # VK-правда: уровень >= 5 И все 9 ядерных разделов в истории
        level, _ = calculate_rank(user)
        history = _readings_history(user)
        used_sections = {h.get("section") for h in history}
        core_sections = {
            "sex", "money", "shadow", "final", "synastry",
            "palmistry", "dream", "oracle", "antitaro",
        }
        sections_count = len(core_sections & used_sections)
        completed = level >= 5 and sections_count >= 9
        overall = min(level / 5 if level else 0, sections_count / 9 if sections_count else 0)
        bar_curr = int(round(overall * 9))
        text = (
            f"Разделы: [{sections_count}/9] · Уровень: [{level}/5]\n"
            f"{_progress_bar(bar_curr, 9)}"
        )
        return completed, text

    return False, ""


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


async def _render_skins_menu(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        return

    user = await get_user_by_tg(callback.from_user.id, strict=True)
    if not user:
        return

    active = user.get("active_skin") or "olesya"
    purchased = _owned_skins(user)

    rows = [
        [InlineKeyboardButton(text="✨ Открыть галерею (Mini App)", web_app=WebAppInfo(url=build_tma_url("guides")))],
    ]
    for skin_key in SKIN_MAP.keys():
        name = _skin_label(skin_key)
        if skin_key == active:
            badge = "✅"
        elif skin_key in purchased:
            badge = "✨"
        elif skin_key in _QUEST_SKINS:
            quest_done, _ = _get_skin_quest_progress(user, skin_key)
            badge = "🎁" if quest_done else "🏆"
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


@router.callback_query(F.data == "tg:skins")
async def cb_skins_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    await _render_skins_menu(callback)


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
    quest_block = ""
    if skin_key == active:
        buttons.append([InlineKeyboardButton(text="✅ Уже активен", callback_data="tg:skins")])
    elif skin_key in purchased:
        buttons.append([InlineKeyboardButton(text="✨ Выбрать проводника", callback_data=f"tg:skin_use:{skin_key}")])
    elif skin_key in _QUEST_SKINS:
        is_unlocked_by_quest, quest_text = _get_skin_quest_progress(user, skin_key)
        if quest_text:
            quest_block = f"\n\n🎯 <b>Достижение проводника:</b>\n{html.escape(quest_text)}"
        if is_unlocked_by_quest:
            buttons.append(
                [InlineKeyboardButton(text="🎁 Забрать бесплатно!", callback_data=f"tg:skin_claim:{skin_key}")]
            )
    else:
        if balance >= SKIN_UNLOCK_COST:
            buttons.append(
                [InlineKeyboardButton(text=f"🔓 Открыть за {SKIN_UNLOCK_COST} ✨", callback_data=f"tg:skin_buy:{skin_key}")]
            )
        else:
            buttons.append([InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")])
    buttons.append([InlineKeyboardButton(text="⬅️ К списку проводников", callback_data="tg:skins")])

    desc = html.escape(_skin_desc(skin_key) or "Уникальный стиль ИИ-проводника.")
    text = (
        f"🎭 <b>{html.escape(_skin_label(skin_key))}</b>\n\n"
        f"{desc}{quest_block}\n\n"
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

    await update_tg_user(callback.from_user.id, _activate_skin_updates(user, skin_key))
    await callback.answer(f"Проводник {_skin_label(skin_key)} активирован ✨")
    await _render_skins_menu(callback)


@router.callback_query(F.data.startswith("tg:skin_claim:"))
async def cb_skin_claim(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    skin_key = (callback.data or "").split(":", 2)[-1]
    if skin_key not in SKIN_MAP:
        await callback.answer()
        return

    if skin_key not in _QUEST_SKINS:
        await callback.answer(
            "Этот проводник открывается за энергию в магазине, а не за достижение.",
            show_alert=True,
        )
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user:
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    if skin_key in _owned_skins(user):
        await update_tg_user(tg_id, _activate_skin_updates(user, skin_key))
        await callback.answer("Уже открыт, активирован ✨")
        await _render_skins_menu(callback)
        return

    is_unlocked_by_quest, _ = _get_skin_quest_progress(user, skin_key)
    if not is_unlocked_by_quest:
        await callback.answer("Условия квеста ещё не выполнены!", show_alert=True)
        return

    account_id = str(user.get("account_id") or tg_id)
    lock_key = f"skin_claim:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        await callback.answer("Подожди секунду…")
        return

    try:
        purchased = list(user.get("purchased_skins") or [])
        if skin_key not in purchased:
            purchased.append(skin_key)
        updated = await update_tg_user(
            tg_id,
            _activate_skin_updates(user, skin_key, {"purchased_skins": purchased}),
        )
        if not updated:
            await callback.answer("Не удалось сохранить награду, попробуй позже", show_alert=True)
            return

        await callback.answer(f"Проводник {_skin_label(skin_key)} получен бесплатно! 🎁✨")
        await _render_skins_menu(callback)
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data.startswith("tg:skin_buy:"))
async def cb_skin_buy(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    skin_key = (callback.data or "").split(":", 2)[-1]
    if skin_key not in SKIN_MAP:
        await callback.answer()
        return

    if skin_key in _QUEST_SKINS:
        await callback.answer(
            "Этого проводника нельзя купить — он открывается только за выполнение достижения!",
            show_alert=True,
        )
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    account_id = str(user["account_id"])
    if skin_key in _owned_skins(user):
        await update_tg_user(tg_id, _activate_skin_updates(user, skin_key))
        await callback.answer("Уже открыт, активирован ✨")
        await _render_skins_menu(callback)
        return

    lock_key = f"skin_buy:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        await callback.answer("Подожди секунду…")
        return

    try:
        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        if skin_key in _owned_skins(fresh_user):
            await update_tg_user(tg_id, _activate_skin_updates(fresh_user, skin_key))
            await callback.answer("Уже открыт, активирован ✨")
            await _render_skins_menu(callback)
            return

        purchased = list(fresh_user.get("purchased_skins") or ["olesya"])
        new_balance = await spend_user_balance_by_account(account_id, SKIN_UNLOCK_COST)
        if new_balance is None:
            await callback.answer("Недостаточно энергии!", show_alert=True)
            return

        if skin_key not in purchased:
            purchased.append(skin_key)
        updated = await update_tg_user(
            tg_id,
            _activate_skin_updates(fresh_user, skin_key, {"purchased_skins": purchased}),
        )
        if not updated:
            await add_energy_by_account(account_id, SKIN_UNLOCK_COST)
            await callback.answer("Ошибка сохранения, энергия возвращена", show_alert=True)
            return

        await callback.answer(f"Открыт и активирован: {_skin_label(skin_key)} ✨")
        await _render_skins_menu(callback)
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:grimoire")
async def cb_grimoire_hub(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    user = await get_user_by_tg(callback.from_user.id)
    unlocked = (user or {}).get("unlocked_cards") or {}
    history = (user or {}).get("readings_history") or []
    unlocked_cnt = len(unlocked) if isinstance(unlocked, (dict, list)) else 0
    history_cnt = len(history) if isinstance(history, list) else 0

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✨ Открыть Гримуар (Mini App)", web_app=WebAppInfo(url=build_tma_url("grimoire")))],
            [InlineKeyboardButton(text=f"🃏 Собранные карты ({unlocked_cnt}/78)", callback_data="tg:grimoire_cards")],
            [InlineKeyboardButton(text=f"📜 История разборов ({history_cnt})", callback_data="tg:history")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "📖 <b>Гримуар</b>\n\n"
        "Здесь хранятся твои открытые Арканы Таро и архив последних разборов:",
        reply_markup=kb,
        photo_path=resolve_asset_path("uslugi/grimoire.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:grimoire_cards")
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
        empty_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="⬅️ В Гримуар", callback_data="tg:grimoire")],
                [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
            ]
        )
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "🃏 <b>Коллекция карт пока пуста</b>\n\n"
            "Открывай «Карту дня» и делай расклады Таро — каждая выпавшая карта сохранится здесь навсегда.",
            reply_markup=empty_kb,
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
    rows.append([InlineKeyboardButton(text="⬅️ В Гримуар", callback_data="tg:grimoire")])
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
    db = get_tarot_db() or {}
    if str(cid) not in {str(k) for k in db.keys()}:
        return

    cdata = get_card_data(cid)
    cname = html.escape(cdata.get("name") or f"Аркан #{cid}")
    raw_meaning = str(
        cdata.get("meaning")
        or cdata.get("description")
        or "Сакральный аркан колоды АНТИ-ТАР."
    )
    if len(raw_meaning) > 800:
        raw_meaning = raw_meaning[:799].rstrip() + "…"
    meaning = html.escape(raw_meaning)

    photo = resolve_asset_path(f"{cid}.jpeg")

    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="⬅️ К собранным картам", callback_data="tg:grimoire_cards")]]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🃏 <b>{cname}</b>\n\n{meaning}",
        reply_markup=kb,
        photo_path=photo,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:my_seal")
async def cb_my_seal(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user:
        return

    purchased_sections = dict(user.get("purchased_sections") or {})
    cipher = str(purchased_sections.get("shadow_cipher") or "").strip().upper()
    if len(cipher) != 6:
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        cipher = "AT" + "".join(secrets.choice(alphabet) for _ in range(4))
        purchased_sections["shadow_cipher"] = cipher
        await update_tg_user(tg_id, {"purchased_sections": purchased_sections})

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🔮 <b>Мой шифр</b>\n\n"
        f"Твой персональный теневой код:\n"
        f"<code>{html.escape(cipher)}</code>\n\n"
        f"Нажми на код, чтобы скопировать, и поделись им с друзьями!",
        reply_markup=back_to_menu_kb(),
        message_id=callback.message.message_id,
    )
