"""Натальные разборы, синастрия и доставка PDF-отчётов в Telegram-боте АНТИ-ТАР."""

import datetime
import html
import json
import os
import re
from typing import Optional

from aiogram import Bot, F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from ai.sections import generate_section
from bots.tg.keyboards import back_to_menu_kb
from bots.tg.reading_delivery import clear_reading_delivered, deliver_reading, reading_was_delivered
from bots.tg.ui import TheatricalLoader, ghost_edit
from cache import (
    acquire_distributed_lock,
    get_fsm_state,
    platform_key,
    release_distributed_lock,
    set_fsm_state,
)
from database import (
    UserStorageError,
    add_energy_by_account,
    get_user_by_tg,
    spend_user_balance_by_account,
    update_tg_user,
)

router = Router(name="services")

# Цены услуг: единый прайс с VK (эталон - VK, спринт 2026-12). Энергия общая
# для обеих платформ через account_id, разные цены создавали арбитраж.
SERVICE_SECTIONS: dict[str, dict] = {
    "sex": {
        "title": "🔥 Сексуальность и Страсть",
        "cost": 1000,
        "desc": "Глубокий анализ Венеры и Марса: природа притяжения, близости и скрытых желаний.",
        "image": "cards/uslugi/sex.jpeg",
    },
    "money": {
        "title": "💰 Денежный поток",
        "cost": 900,
        "desc": "Разбор 2-го и 10-го домов натальной карты: точки финансового роста и самореализации.",
        "image": "cards/uslugi/Money.jpeg",
    },
    "shadow": {
        "title": "🌑 Теневая сторона",
        "cost": 700,
        "desc": "Исследование Лилит и Селены: скрытые грани личности, страхи и ресурс трансформации.",
        "image": "cards/uslugi/DEMONS.jpeg",
    },
    "final": {
        "title": "🌟 Путь Души",
        "cost": 1200,
        "desc": "Итоговый вектор предназначения, кармические ориентиры и светлый совет для души.",
        "image": "cards/uslugi/WAYLIFE.jpeg",
    },
    "synastry": {
        "title": "💞 Совместимость (Синастрия)",
        "cost": 1500,
        "desc": "Анализ союза двух людей: притяжение, точки гармонии, уроки и потенциал отношений.",
        "image": "cards/uslugi/SINISTRY.jpeg",
    },
}

_DATE_IN_TEXT_RE = re.compile(r"(\d{2})\.(\d{2})\.(\d{4})")


class _WaitingSynastryPartnerFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        if not message.from_user or not message.text:
            return False
        raw = await get_fsm_state(platform_key("tg", message.from_user.id))
        if not raw:
            return False
        try:
            state = json.loads(raw)
            return state.get("step") == "tg_waiting_synastry_partner"
        except Exception:
            return False


def _effective_cost(key: str, user: Optional[dict]) -> tuple[int, bool]:
    """Возвращает (стоимость, открыто_по_натальной_карте)."""
    base_cost = int(SERVICE_SECTIONS[key]["cost"])
    if key != "synastry" and user:
        purchased = user.get("purchased_sections") or {}
        if user.get("has_full_chart") or purchased.get("all"):
            return 0, True
    return base_cost, False


def _existing_photo(path: Optional[str]) -> Optional[str]:
    if path and os.path.exists(path):
        return path
    return None


_SERVICE_KEYS = list(SERVICE_SECTIONS.keys())


def _service_carousel_kb(idx: int, key: str, cost: int, is_free: bool, can_afford: bool) -> InlineKeyboardMarkup:
    total = len(_SERVICE_KEYS)
    prev_idx = (idx - 1) % total
    next_idx = (idx + 1) % total
    rows = [
        [
            InlineKeyboardButton(text="◀️", callback_data=f"tg:services:{prev_idx}"),
            InlineKeyboardButton(text=f"{idx + 1} / {total}", callback_data="tg:noop"),
            InlineKeyboardButton(text="▶️", callback_data=f"tg:services:{next_idx}"),
        ]
    ]
    if is_free:
        rows.append([InlineKeyboardButton(text="✨ Открыть разбор (0 ✨)", callback_data=f"tg:svc_go:{key}")])
    elif can_afford:
        rows.append([InlineKeyboardButton(text=f"✨ Открыть разбор ({cost} ✨)", callback_data=f"tg:svc_go:{key}")])
    else:
        rows.append([InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")])
        rows.append([InlineKeyboardButton(text="👥 Пригласить друга (+150 ✨)", callback_data="tg:referral")])
    rows.append([InlineKeyboardButton(text="⬅️ Назад в каталог", callback_data="tg:catalog")])
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _services_menu_kb() -> InlineKeyboardMarkup:
    rows = []
    for key, svc in SERVICE_SECTIONS.items():
        rows.append(
            [InlineKeyboardButton(text=svc["title"], callback_data=f"tg:svc:{key}")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _service_detail_kb(key: str, cost: int, is_free: bool, can_afford: bool, back_branch: str = "") -> InlineKeyboardMarkup:
    rows = []
    if is_free:
        rows.append(
            [InlineKeyboardButton(text="✨ Открыть разбор (0 ✨)", callback_data=f"tg:svc_go:{key}")]
        )
    elif can_afford:
        rows.append(
            [InlineKeyboardButton(text=f"✨ Открыть разбор ({cost} ✨)", callback_data=f"tg:svc_go:{key}")]
        )
    else:
        rows.append(
            [InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")]
        )
        rows.append(
            [InlineKeyboardButton(text="👥 Пригласить друга (+150 ✨)", callback_data="tg:referral")]
        )
    if back_branch:
        rows.append([InlineKeyboardButton(text="⬅️ К подборке", callback_data=f"tg:sit_res:{back_branch}")])
    else:
        rows.append([InlineKeyboardButton(text="⬅️ К списку услуг", callback_data="tg:services")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _parse_partner_input(text: str) -> Optional[tuple[str, str]]:
    """Извлекает (имя_партнёра, дата_рождения_ДД.ММ.ГГГГ) из сообщения пользователя."""
    match = _DATE_IN_TEXT_RE.search(text)
    if not match:
        return None
    date_str = f"{match.group(1)}.{match.group(2)}.{match.group(3)}"
    try:
        parsed_dt = datetime.datetime.strptime(date_str, "%d.%m.%Y")
        if not (1920 <= parsed_dt.year <= datetime.datetime.now().year):
            return None
    except ValueError:
        return None

    name_part = (text[: match.start()] + " " + text[match.end() :]).strip(" ,;-—:\n\t")
    name_part = re.sub(r"\s+", " ", name_part).strip()
    if len(name_part) < 2:
        return None
    return name_part, date_str


def _extract_reading_text(value: object) -> str:
    """Рекурсивно извлекает читаемый текст из dict/list ответа ИИ."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        parts = [_extract_reading_text(item) for item in value]
        return "\n".join(p for p in parts if p)
    if isinstance(value, dict):
        parts = []
        for k, v in value.items():
            if k in ("star_code", "error", "status"):
                continue
            extracted = _extract_reading_text(v)
            if extracted:
                parts.append(extracted)
        return "\n\n".join(parts)
    return ""


async def _execute_service_generation(
    bot: Bot,
    chat_id: int,
    tg_id: int,
    key: str,
    *,
    partner_name: str = "",
    partner_date: str = "",
    message_id: Optional[int] = None,
) -> None:
    svc = SERVICE_SECTIONS[key]
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await ghost_edit(
            bot,
            chat_id,
            "Профиль не найден, нажми /start для инициализации.",
            reply_markup=back_to_menu_kb(),
            message_id=message_id,
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"svc:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=60):
        await ghost_edit(
            bot,
            chat_id,
            "⏳ Разбор уже формируется, подожди пару секунд ✨",
            reply_markup=back_to_menu_kb(),
            message_id=message_id,
        )
        return

    cost, _ = _effective_cost(key, user)
    charged = False
    try:
        if cost > 0:
            new_balance = await spend_user_balance_by_account(account_id, cost)
            if new_balance is None:
                await ghost_edit(
                    bot,
                    chat_id,
                    f"⚠️ Недостаточно энергии для разбора (нужно <b>{cost} ✨</b>).",
                    reply_markup=_service_detail_kb(key, cost, False, False),
                    message_id=message_id,
                )
                return
            charged = True
            await clear_reading_delivered(tg_id, key)
        else:
            new_balance = int(user.get("balance") or 0)

        birth_date = user.get("birth_date") or "01.01.1995"
        birth_time = user.get("birth_time") or "12:00"
        birth_city = user.get("birth_city") or ""
        skin = user.get("active_skin") or "olesya"
        purchased_skins = user.get("purchased_skins") or ["olesya"]
        tags = user.get("tags") or []
        first_name = user.get("first_name") or ""

        destiny_data = user.get("destiny_card_data") or {}
        d_card_id = (
            str(destiny_data.get("card_id"))
            if isinstance(destiny_data, dict) and destiny_data.get("card_id") is not None
            else None
        )
        d_card_name = destiny_data.get("card_name") if isinstance(destiny_data, dict) else None
        current_date_str = datetime.datetime.now().strftime("%d.%m.%Y")

        async with TheatricalLoader(bot, chat_id, f"🔮 Настраиваюсь на разбор «{svc['title']}»..."):
            result = await generate_section(
                section=key,
                date=birth_date,
                time=birth_time,
                city=birth_city,
                core_profile=user.get("core_profile") or "",
                first_name=first_name,
                partner_name=partner_name,
                partner_date=partner_date,
                skin=skin,
                card_id=d_card_id,
                tags=tags,
                return_json=True,
                current_date=current_date_str,
                purchased_skins=purchased_skins,
            )

        if isinstance(result, dict):
            err_marker = result.get("text")
            if err_marker in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
                raise RuntimeError(f"AI generation failed for section={key}: {err_marker}")
            reading = (
                result.get("text")
                or result.get("text_content")
                or result.get("reading")
                or result.get("analysis")
                or result.get("interpretation")
                or ""
            )
            if not isinstance(reading, str) or not reading.strip():
                reading = _extract_reading_text(result)
            reading = str(reading).strip()
        elif isinstance(result, list):
            reading = _extract_reading_text(result)
        elif isinstance(result, str):
            reading = result.strip()
        else:
            reading = ""

        if not reading or reading in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            raise RuntimeError(f"AI generation failed for section={key}: {reading or type(result).__name__}")

        purchased = dict(user.get("purchased_sections") or {})
        user_updates: dict = {
            "purchased_sections": purchased,
            "rituals_count": int(user.get("rituals_count") or 0) + 1,
        }
        if key == "synastry":
            user_updates["compatibility_partners_count"] = int(user.get("compatibility_partners_count") or 0) + 1
        else:
            purchased[key] = True
        await update_tg_user(tg_id, user_updates)

        birth_info = f"{birth_date} {birth_time} {birth_city}".strip()
        basis = [f"Натальная карта: {birth_info}"]
        if key == "synastry" and partner_name:
            birth_info = f"{birth_info} | Партнёр: {partner_name} ({partner_date})"
            basis.append(f"Партнёр: {partner_name} ({partner_date})")

        if d_card_name:
            basis.append(f"Карта Судьбы: {d_card_name}")

        await deliver_reading(
            bot,
            chat_id,
            tg_id,
            section=key,
            title=svc["title"],
            reading_text=reading,
            skin_key=skin,
            user_name=first_name or "Путник",
            birth_info=birth_info,
            basis_lines=basis,
            card_ids=[d_card_id] if d_card_id else None,
            card_names=[d_card_name] if d_card_name else None,
            raw_data=result if isinstance(result, dict) else None,
            footer_note=f"⚡ Остаток энергии: <b>{new_balance} ✨</b>",
        )
    except Exception as e:
        logger.error(f"Ошибка генерации услуги ({key}, tg_id={tg_id}): {e}")
        _delivered = await reading_was_delivered(tg_id, key)
        if charged and cost > 0 and not _delivered:
            await add_energy_by_account(account_id, cost)
        elif _delivered:
            logger.warning(f"Service {key} already delivered to tg_id={tg_id} - refund suppressed")
        refund_note = (
            "\n<i>(Списанная энергия автоматически возвращена на баланс.)</i>"
            if charged and cost > 0 and not _delivered
            else ""
        )
        await ghost_edit(
            bot,
            chat_id,
            f"✦ Разбор уже доставлен выше в чате ✨{refund_note}" if _delivered else f"Звезды сегодня туманны, попробуй через минуту ✨{refund_note}",
            reply_markup=back_to_menu_kb(),
            message_id=message_id,
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:services")
@router.callback_query(F.data.startswith("tg:services:"))
async def cb_services_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    raw = callback.data or ""
    idx = 0
    if raw.startswith("tg:services:"):
        tail = raw.split(":", 2)[-1]
        if tail.isdigit():
            idx = int(tail) % len(_SERVICE_KEYS)

    key = _SERVICE_KEYS[idx]
    svc = SERVICE_SECTIONS[key]
    user = await get_user_by_tg(callback.from_user.id)
    balance = int((user or {}).get("balance") or 0)
    cost, is_free = _effective_cost(key, user)
    can_afford = is_free or balance >= cost

    if is_free:
        status_line = "✅ <b>Открыто по Натальной карте</b> (0 ✨)"
    elif can_afford:
        status_line = f"✨ Стоимость: <b>{cost} ✨</b> | Баланс: <b>{balance} ✨</b>"
    else:
        status_line = f"⚠️ Не хватает энергии (нужно <b>{cost} ✨</b>, баланс <b>{balance} ✨</b>)"

    text = (
        f"🌌 <b>Натальные разборы и PDF ({idx + 1}/{len(_SERVICE_KEYS)})</b>\n\n"
        f"<b>{html.escape(svc['title'])}</b>\n"
        f"{html.escape(svc['desc'])}\n\n"
        f"{status_line}\n"
        "📜 После разбора ты получишь персональный <b>PDF-отчёт</b>."
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_service_carousel_kb(idx, key, cost, is_free, can_afford),
        photo_path=_existing_photo(svc.get("image")),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:svc:"))
async def cb_service_detail(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    parts = (callback.data or "").split(":")
    key = parts[2] if len(parts) > 2 else ""
    back_branch = parts[3] if len(parts) > 3 else ""
    svc = SERVICE_SECTIONS.get(key)
    if not svc:
        return

    user = await get_user_by_tg(callback.from_user.id)
    balance = int((user or {}).get("balance") or 0)
    cost, is_free = _effective_cost(key, user)
    can_afford = is_free or balance >= cost

    if is_free:
        status_line = "✅ <b>Открыто по Натальной карте</b> (0 ✨)"
    elif can_afford:
        status_line = f"✨ Стоимость: <b>{cost} ✨</b> | Твой баланс: <b>{balance} ✨</b>"
    else:
        status_line = (
            f"⚠️ Не хватает энергии (стоимость: <b>{cost} ✨</b>, "
            f"баланс: <b>{balance} ✨</b>)"
        )

    text = (
        f"<b>{html.escape(svc['title'])}</b>\n\n"
        f"{html.escape(svc['desc'])}\n\n"
        f"{status_line}\n"
        "📜 После разбора ты также получишь персональный <b>PDF-отчёт</b>."
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_service_detail_kb(key, cost, is_free, can_afford, back_branch=back_branch),
        photo_path=_existing_photo(svc.get("image")),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:svc_go:"))
async def cb_service_go(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    parts = (callback.data or "").split(":")
    key = parts[2] if len(parts) > 2 else ""
    back_branch = parts[3] if len(parts) > 3 else ""
    svc = SERVICE_SECTIONS.get(key)
    if not svc:
        await callback.answer("Раздел не найден", show_alert=True)
        return

    tg_id = callback.from_user.id
    try:
        user = await get_user_by_tg(tg_id, strict=True)
    except UserStorageError:
        await callback.answer("Звёзды сегодня туманны, попробуй через минуту.", show_alert=True)
        return
    if not user or not user.get("account_id"):
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    if key == "synastry":
        cost, _ = _effective_cost(key, user)
        balance = int(user.get("balance") or 0)
        if balance < cost:
            await callback.answer()
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                f"⚠️ Недостаточно энергии для синастрии (нужно <b>{cost} ✨</b>, баланс: <b>{balance} ✨</b>).",
                reply_markup=_service_detail_kb(key, cost, False, False),
                message_id=callback.message.message_id,
            )
            return

        await callback.answer("Жду данные партнёра ✨")
        await set_fsm_state(
            platform_key("tg", tg_id),
            json.dumps({"step": "tg_waiting_synastry_partner"}),
        )
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "💞 <b>Синастрия — настройка на союз</b>\n\n"
            "Напиши одним сообщением <b>имя и дату рождения партнёра</b> "
            "(например, <code>Анна 12.05.1994</code>):",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="⬅️ Назад", callback_data="tg:svc:synastry")],
                ]
            ),
            message_id=callback.message.message_id,
        )
        return

    await callback.answer("Настраиваюсь на поток и готовлю разбор ✨")
    await _execute_service_generation(
        callback.bot,
        callback.message.chat.id,
        tg_id,
        key,
        message_id=callback.message.message_id,
    )


@router.message(_WaitingSynastryPartnerFilter())
async def msg_synastry_partner(message: Message) -> None:
    if not message.from_user or not message.text or not message.bot:
        return

    tg_id = message.from_user.id
    parsed = _parse_partner_input(message.text)
    if not parsed:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Не распознала имя и дату рождения.\n"
            "Напиши в формате: <code>Анна 12.05.1994</code>:",
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="⬅️ Назад", callback_data="tg:svc:synastry")],
                ]
            ),
        )
        return

    partner_name, partner_date = parsed
    await set_fsm_state(platform_key("tg", tg_id), "")
    await _execute_service_generation(
        message.bot,
        message.chat.id,
        tg_id,
        "synastry",
        partner_name=partner_name,
        partner_date=partner_date,
    )
