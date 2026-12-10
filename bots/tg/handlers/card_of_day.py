"""Хендлеры «Карта дня» и базового онбординга даты рождения в Telegram-боте."""

import datetime
import html
import json
import os
import random
import re
from typing import Optional

from aiogram import F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from ai.sections import generate_section
from bots.tg.keyboards import back_to_menu_kb
from bots.tg.profile_utils import compute_daily_streak_update, get_lunar_phase_info, get_seasonal_line
from bots.tg.reading_delivery import deliver_reading, format_ai_reading
from bots.tg.ui import TheatricalLoader, ghost_edit
from cache import (
    acquire_distributed_lock,
    get_birth_data_or_fallback,
    get_fsm_state,
    platform_key,
    release_distributed_lock,
    set_fsm_state,
    set_temp_birth_data,
)
from cards_data import get_card_data, get_tarot_db
from database import UserStorageError, add_energy_by_account, get_user_by_tg, update_tg_user

router = Router(name="card_of_day")

_DATE_RE = re.compile(r"^\s*(\d{2})\.(\d{2})\.(\d{4})\s*$")


class _WaitingBirthDateFilter(BaseFilter):
    async def __call__(self, message: Message) -> bool:
        if not message.from_user or not message.text:
            return False
        raw = await get_fsm_state(platform_key("tg", message.from_user.id))
        if not raw:
            return False
        try:
            state = json.loads(raw)
            return state.get("step") == "tg_waiting_birth_date"
        except Exception:
            return False


def _sync_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✦ СДВИНУТЬ КОЛОДУ", callback_data="tg:card_of_day_draw")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _check_cooldown_hours(user: dict) -> Optional[str]:
    purchased = user.get("purchased_sections") or {}
    last_used_str = purchased.get("card_of_day_last_used")
    if not last_used_str:
        return None
    try:
        last_time = datetime.datetime.fromisoformat(last_used_str)
        if last_time.tzinfo is None:
            last_time = last_time.replace(tzinfo=datetime.timezone.utc)
        elapsed = (datetime.datetime.now(datetime.timezone.utc) - last_time).total_seconds()
        if elapsed < 24 * 3600:
            rem_h = max(1, int((24 * 3600 - elapsed) // 3600))
            return (
                f"✨ <b>Сегодняшнее напутствие уже открыто.</b>\n\n"
                f"Возвращайся примерно через <b>{rem_h} ч.</b> за новой картой дня!"
            )
    except Exception:
        pass
    return None


async def _show_sync_screen(
    bot,
    chat_id: int,
    user: dict,
    *,
    message_id: Optional[int] = None,
) -> None:
    cooldown_msg = _check_cooldown_hours(user)
    if cooldown_msg:
        await ghost_edit(
            bot,
            chat_id,
            cooldown_msg,
            reply_markup=back_to_menu_kb(),
            message_id=message_id,
        )
        return

    photo = "cards/uslugi/cardofday.jpeg"
    if not os.path.exists(photo):
        photo = None

    lunar_name, lunar_hint = get_lunar_phase_info()
    seasonal = get_seasonal_line()
    extra = f"\n{seasonal}" if seasonal else ""

    await ghost_edit(
        bot,
        chat_id,
        "🔮 <b>ШАГ 2 ИЗ 3: СИНХРОНИЗАЦИЯ</b>\n\n"
        f"{lunar_name} — <i>{lunar_hint}</i>{extra}\n\n"
        "Сосредоточься на своём дне и нажми кнопку ниже, чтобы вытянуть карту.",
        reply_markup=_sync_kb(),
        photo_path=photo,
        message_id=message_id,
    )


@router.callback_query(F.data == "tg:card_of_day")
async def cb_card_of_day(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "Звёзды сегодня туманны, нажми /start для обновления профиля.",
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    birth_data = await get_birth_data_or_fallback(platform_key("tg", tg_id), user=user)
    if not birth_data and not user.get("birth_date"):
        await set_fsm_state(
            platform_key("tg", tg_id),
            json.dumps({"step": "tg_waiting_birth_date", "target": "card_of_day"}),
        )
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "🔮 <b>Калибровка натальной линии</b>\n\n"
            "Чтобы я могла настроиться на твою энергию, напиши свою <b>дату рождения</b> "
            "в формате <code>ДД.ММ.ГГГГ</code> (например, <code>15.04.1990</code>):",
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    await _show_sync_screen(
        callback.bot,
        callback.message.chat.id,
        user,
        message_id=callback.message.message_id,
    )


@router.message(_WaitingBirthDateFilter())
async def msg_birth_date_input(message: Message) -> None:
    if not message.from_user or not message.text or not message.bot:
        return

    tg_id = message.from_user.id
    match = _DATE_RE.match(message.text)
    if not match:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Не распознала формат. Напиши дату рождения как <code>15.04.1990</code>:",
            reply_markup=back_to_menu_kb(),
        )
        return

    date_str = f"{match.group(1)}.{match.group(2)}.{match.group(3)}"
    try:
        parsed_dt = datetime.datetime.strptime(date_str, "%d.%m.%Y")
        if not (1920 <= parsed_dt.year <= datetime.datetime.now().year):
            raise ValueError("year out of range")
    except ValueError:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Проверь дату — она должна быть реальной (например, <code>15.04.1990</code>):",
            reply_markup=back_to_menu_kb(),
        )
        return

    core_profile = f"{date_str} 12:00 Не указан"
    await set_temp_birth_data(platform_key("tg", tg_id), {"date": date_str, "time": "12:00", "city": ""})
    await set_fsm_state(platform_key("tg", tg_id), "")
    updated = await update_tg_user(
        tg_id,
        {"birth_date": date_str, "core_profile": core_profile, "is_registered": True},
    )
    user = updated or await get_user_by_tg(tg_id) or {}
    await _show_sync_screen(message.bot, message.chat.id, user)


@router.callback_query(F.data == "tg:card_of_day_draw")
async def cb_card_of_day_draw(callback: CallbackQuery) -> None:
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

    lock_key = f"card_of_day:{user.get('account_id') or tg_id}"
    if not await acquire_distributed_lock(lock_key, ttl=60):
        await callback.answer("Карта уже открывается, подожди пару секунд ✨")
        return

    await callback.answer("Тяну карту из колоды ✨")
    try:
        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        cooldown_msg = _check_cooldown_hours(fresh_user)
        if cooldown_msg:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                cooldown_msg,
                reply_markup=back_to_menu_kb(),
                message_id=callback.message.message_id,
            )
            return

        db = get_tarot_db()
        if not db:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                "Колода временно недоступна. Попробуй через минуту.",
                reply_markup=back_to_menu_kb(),
                message_id=callback.message.message_id,
            )
            return

        card_id = random.choice(list(db.keys()))
        card_data = get_card_data(card_id)
        card_raw_name = str(card_data.get("name") or f"Аркан #{card_id}")

        birth_date = fresh_user.get("birth_date") or "01.01.1995"
        birth_time = fresh_user.get("birth_time") or "12:00"
        birth_city = fresh_user.get("birth_city") or ""
        skin = fresh_user.get("active_skin") or "olesya"
        purchased_skins = fresh_user.get("purchased_skins") or ["olesya"]
        tags = fresh_user.get("tags") or []

        async with TheatricalLoader(callback.bot, callback.message.chat.id, "🃏 Тасую колоду дня..."):
            raw_reading = await generate_section(
                section="card_of_day",
                date=birth_date,
                time=birth_time,
                city=birth_city,
                core_profile=fresh_user.get("core_profile") or "",
                first_name=fresh_user.get("first_name") or "",
                skin=skin,
                card_id=card_id,
                card_data=card_data,
                tags=tags,
                return_json=True,
                purchased_skins=purchased_skins,
            )
            reading = format_ai_reading(raw_reading)

        if not reading:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                "Звезды сегодня туманны, попробуй через минуту ✨",
                reply_markup=back_to_menu_kb(),
                message_id=callback.message.message_id,
            )
            return

        # Фиксируем кулдаун и кэш Карты Дня ДО начисления энергии
        purchased = dict(fresh_user.get("purchased_sections") or {})
        purchased["card_of_day_last_used"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        purchased["daily_card_cache"] = {
            "id": str(card_id),
            "card_id": str(card_id),
            "name": card_raw_name,
            "reading": reading[:2000],
        }
        _raw_unlocked = fresh_user.get("unlocked_cards")
        unlocked = (
            dict(_raw_unlocked) if isinstance(_raw_unlocked, dict)
            else {str(i): True for i in _raw_unlocked if i not in (None, "")} if isinstance(_raw_unlocked, list)
            else {}
        )
        # Первое касание не затираем (паритет с VK на связанном аккаунте)
        unlocked.setdefault(str(card_id), card_raw_name)

        new_streak, today_str, streak_changed = compute_daily_streak_update(fresh_user)
        user_updates: dict = {
            "purchased_sections": purchased,
            "unlocked_cards": unlocked,
            "rituals_count": int(fresh_user.get("rituals_count") or 0) + 1,
            "total_cards_received": int(fresh_user.get("total_cards_received") or 0) + 1,
        }
        if streak_changed:
            user_updates["last_active_date"] = today_str
            user_updates["visit_streak"] = new_streak

        saved = await update_tg_user(tg_id, user_updates)
        if not saved:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                "Звезды сегодня туманны, попробуй через минуту ✨",
                reply_markup=back_to_menu_kb(),
                message_id=callback.message.message_id,
            )
            return

        account_id = fresh_user.get("account_id")
        if account_id:
            await add_energy_by_account(str(account_id), 100)

        lunar_name, _ = get_lunar_phase_info()
        basis = [
            f"Выпавшая карта: {card_raw_name}",
            f"Натальные данные: {birth_date}",
            f"Астрофон: {lunar_name}",
        ]
        await deliver_reading(
            callback.bot,
            callback.message.chat.id,
            tg_id,
            section="card_of_day",
            title=f"Карта дня: {card_raw_name}",
            reading_text=reading,
            skin_key=skin,
            user_name=fresh_user.get("first_name") or "Путник",
            birth_info=f"{birth_date} {birth_time} {birth_city}".strip(),
            basis_lines=basis,
            card_ids=[str(card_id)],
            card_names=[card_data.get("name") or f"Аркан #{card_id}"],
            footer_note="⚡ <i>Награда за ритуал: +100 энергии</i>",
        )
        anim_path = os.path.join("cards", "animated", f"{card_id}.mp4")
        if os.path.isfile(anim_path):
            try:
                await callback.bot.send_animation(
                    callback.message.chat.id,
                    FSInputFile(anim_path),
                    caption=f"✨ <b>Оживший Аркан:</b> {html.escape(card_raw_name)}",
                    parse_mode="HTML",
                )
            except Exception as ae:
                logger.warning(f"Не удалось отправить анимацию карты {card_id}: {ae}")
    except Exception as e:
        logger.error(f"Ошибка cb_card_of_day_draw (tg_id={tg_id}): {e}")
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "Звезды сегодня туманны, попробуй через минуту ✨",
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
    finally:
        await release_distributed_lock(lock_key)
