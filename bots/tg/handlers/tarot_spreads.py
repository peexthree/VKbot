"""Расклады Таро для Telegram-бота АНТИ-ТАР."""

import html
import os
import random

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from loguru import logger

from ai.logic import generate_text
from bots.tg.keyboards import back_to_menu_kb
from bots.tg.ui import ghost_edit, start_dynamic_typing
from cache import acquire_distributed_lock, release_distributed_lock
from cards_data import get_card_data, get_tarot_db
from configs.tarot_spreads import TAROT_SPREADS
from database import (
    add_energy_by_account,
    get_user_by_tg,
    spend_user_balance_by_account,
    update_tg_user,
)
from prompts.personas import get_skin_prompt

router = Router(name="tarot_spreads")


def _tarot_menu_kb() -> InlineKeyboardMarkup:
    rows = []
    for key, spread in TAROT_SPREADS.items():
        rows.append(
            [InlineKeyboardButton(text=spread["menu_title"], callback_data=f"tg:spread:{key}")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _spread_detail_kb(key: str, cost: int, can_afford: bool) -> InlineKeyboardMarkup:
    rows = []
    if can_afford:
        rows.append(
            [InlineKeyboardButton(text=f"✨ Открыть расклад ({cost} ✨)", callback_data=f"tg:spread_go:{key}")]
        )
    else:
        rows.append(
            [InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ К списку раскладов", callback_data="tg:tarot_menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.callback_query(F.data == "tg:tarot_menu")
async def cb_tarot_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.message or not callback.bot:
        return
    text = (
        "🔮 <b>Сакральные расклады Таро</b>\n\n"
        "Выбери расклад, который откликается твоему запросу:"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_tarot_menu_kb(),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:spread:"))
async def cb_spread_detail(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    key = (callback.data or "").split(":", 2)[-1]
    spread = TAROT_SPREADS.get(key)
    if not spread:
        return

    user = await get_user_by_tg(callback.from_user.id)
    balance = int((user or {}).get("balance") or 0)
    cost = int(spread.get("cost") or 0)
    can_afford = balance >= cost

    photo = f"cards/{spread['image_name']}" if spread.get("image_name") else None
    if photo and not os.path.exists(photo):
        photo = None

    title = html.escape(spread["title"])
    desc = html.escape(spread["desc"])
    status_line = (
        f"✅ Твой баланс: <b>{balance} ✨</b>"
        if can_afford
        else f"⚠️ Не хватает энергии (баланс: <b>{balance} ✨</b>, нужно: <b>{cost} ✨</b>)"
    )

    text = (
        f"<b>{title}</b>\n\n"
        f"{desc}\n\n"
        f"🃏 Карт в раскладе: <b>{spread['cards_count']}</b>\n"
        f"{status_line}"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_spread_detail_kb(key, cost, can_afford),
        photo_path=photo,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:spread_go:"))
async def cb_spread_execute(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    key = (callback.data or "").split(":", 2)[-1]
    spread = TAROT_SPREADS.get(key)
    if not spread:
        await callback.answer("Расклад не найден", show_alert=True)
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user or not user.get("account_id"):
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    account_id = str(user["account_id"])
    cost = int(spread.get("cost") or 0)
    lock_key = f"spread:{account_id}"

    if not await acquire_distributed_lock(lock_key, ttl=45):
        await callback.answer("Расклад уже формируется, подожди ✨")
        return

    await callback.answer("Тасую колоду и настраиваюсь на поток ✨")
    charged = False
    try:
        new_balance = await spend_user_balance_by_account(account_id, cost)
        if new_balance is None:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                f"⚠️ Недостаточно энергии для расклада (нужно <b>{cost} ✨</b>).",
                reply_markup=_spread_detail_kb(key, cost, False),
                message_id=callback.message.message_id,
            )
            return
        charged = True

        await start_dynamic_typing(callback.bot, callback.message.chat.id)
        db = get_tarot_db()
        count = int(spread.get("cards_count") or 3)
        all_ids = list(db.keys())
        if len(all_ids) < count:
            raise RuntimeError("Tarot DB is empty")

        chosen_ids = random.sample(all_ids, count)
        positions = spread.get("positions") or []

        cards_block_lines = []
        for idx, cid in enumerate(chosen_ids):
            cdata = get_card_data(cid)
            cname = cdata.get("name") or f"Аркан #{cid}"
            pos_label = positions[idx] if idx < len(positions) else f"Позиция {idx + 1}"
            cards_block_lines.append(f"{idx + 1}. {pos_label} — Карта: {cname}")

        skin = user.get("active_skin") or "olesya"
        skin_prompt = get_skin_prompt(skin)
        name = user.get("first_name") or "Путник"
        birth = user.get("birth_date") or "не указана"

        prompt = (
            f"Ты проводишь сакральный расклад Таро «{spread['title']}» для пользователя {name} "
            f"(дата рождения: {birth}).\n"
            f"Выпавшие карты по позициям:\n" + "\n".join(cards_block_lines) + "\n\n"
            f"Сделай глубокий, точный и поддерживающий разбор каждой позиции и общий вывод-совет. "
            f"Пиши живым русским языком, без markdown-решёток и лишней воды (до 2500 символов)."
        )

        reading = await generate_text(
            prompt=prompt,
            system_instruction_text=skin_prompt,
            max_output_tokens=2048,
        )
        if not reading:
            raise RuntimeError("AI returned empty response")

        # Обновляем коллекцию карт и статистику
        unlocked = dict(user.get("unlocked_cards") or {})
        for cid in chosen_ids:
            unlocked[str(cid)] = int(unlocked.get(str(cid), 0)) + 1

        await update_tg_user(
            tg_id,
            {
                "unlocked_cards": unlocked,
                "rituals_count": int(user.get("rituals_count") or 0) + 1,
                "total_cards_received": int(user.get("total_cards_received") or 0) + len(chosen_ids),
            },
        )

        cards_header = "\n".join(f"• {html.escape(line)}" for line in cards_block_lines)
        full_text = (
            f"🔮 <b>{html.escape(spread['title'])}</b>\n\n"
            f"{cards_header}\n\n"
            f"{html.escape(reading.strip())}\n\n"
            f"⚡ Остаток энергии: <b>{new_balance} ✨</b>"
        )
        # Лимит одного сообщения в Telegram — 4096 символов
        if len(full_text) > 3900:
            full_text = full_text[:3900] + "…"

        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            full_text,
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
    except Exception as e:
        logger.error(f"Ошибка в cb_spread_execute ({key}, tg_id={tg_id}): {e}")
        if charged:
            await add_energy_by_account(account_id, cost)
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "Звезды сегодня туманны, попробуй через минуту ✨\n"
            "<i>(Списанная энергия автоматически возвращена на баланс.)</i>",
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
    finally:
        await release_distributed_lock(lock_key)
