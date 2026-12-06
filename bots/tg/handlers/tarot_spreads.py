"""Расклады Таро для Telegram-бота АНТИ-ТАР."""

import datetime
import html
import json
import os
import random

from aiogram import F, Router
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from loguru import logger

from ai.logic import generate_text
from bots.tg.keyboards import back_to_menu_kb
from bots.tg.pdf_helper import send_reading_pdf
from bots.tg.ui import ghost_edit, resolve_asset_path, start_dynamic_typing
from cache import (
    acquire_distributed_lock,
    get_fsm_state,
    get_tg_file_id,
    platform_key,
    release_distributed_lock,
    set_fsm_state,
    set_tg_file_id,
)
from cards_data import get_card_data, get_tarot_db
from configs.tarot_spreads import TAROT_SPREADS
from database import (
    add_energy_by_account,
    get_user_by_tg,
    spend_user_balance_by_account,
    update_tg_user,
)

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


def _cut_deck_kb(key: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✦ СНЯТЬ КОЛОДУ", callback_data=f"tg:spread_cut:{key}")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="tg:spread_cancel")],
        ]
    )


def _pick_cards_kb(pool: list[str], allow_cancel: bool = False) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(text="🎴", callback_data=f"tg:spread_pick:{cid}")
        for cid in pool
    ]
    rows = [buttons[i : i + 5] for i in range(0, len(buttons), 5)]
    if allow_cancel:
        rows.append([InlineKeyboardButton(text="❌ Отмена", callback_data="tg:spread_cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _show_tarot_menu(callback: CallbackQuery) -> None:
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
        photo_path=resolve_asset_path("uslugi/tarot_cat.jpg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:tarot_menu")
async def cb_tarot_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    await _show_tarot_menu(callback)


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

        db = get_tarot_db()
        all_ids = [str(cid) for cid in db.keys()]
        if not all_ids:
            raise RuntimeError("Tarot DB is empty")

        pool = random.sample(all_ids, min(10, len(all_ids)))
        state_payload = {
            "step": "tg_spread_cut",
            "spread_key": key,
            "pool": pool,
            "drawn_cards": [],
            "cost": cost,
            "new_balance": new_balance,
            "account_id": account_id,
        }
        await set_fsm_state(platform_key("tg", tg_id), json.dumps(state_payload))

        text = (
            f"✨ <b>РИТУАЛ РАСКЛАДА: {html.escape(spread['title'])}</b>\n\n"
            f"Колода перетасована и ждёт твоего прикосновения.\n"
            f"Сосредоточься на своём запросе и сними колоду.\n\n"
            f"⚡ Списано: <b>{cost} ✨</b> | Остаток: <b>{new_balance} ✨</b>"
        )
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            text,
            reply_markup=_cut_deck_kb(key),
            message_id=callback.message.message_id,
        )
    except Exception as e:
        logger.error(f"Ошибка в cb_spread_execute ({key}, tg_id={tg_id}): {e}")
        if charged and cost > 0:
            await add_energy_by_account(account_id, cost)
        await set_fsm_state(platform_key("tg", tg_id), "")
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


@router.callback_query(F.data.startswith("tg:spread_cut:"))
async def cb_spread_cut(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tg_id = callback.from_user.id
    key = (callback.data or "").split(":", 2)[-1]
    raw = await get_fsm_state(platform_key("tg", tg_id))
    try:
        state = json.loads(raw) if raw else {}
    except Exception:
        state = {}

    if not isinstance(state, dict) or state.get("step") != "tg_spread_cut":
        await callback.answer("Сессия расклада истекла. Начни заново ✨", show_alert=True)
        await _show_tarot_menu(callback)
        return

    spread_key = state.get("spread_key") or key
    spread = TAROT_SPREADS.get(spread_key)
    if not spread:
        await callback.answer("Расклад не найден", show_alert=True)
        await set_fsm_state(platform_key("tg", tg_id), "")
        await _show_tarot_menu(callback)
        return

    pool = [str(cid) for cid in (state.get("pool") or [])]
    if not pool:
        db = get_tarot_db()
        all_ids = [str(cid) for cid in db.keys()]
        pool = random.sample(all_ids, min(10, len(all_ids)))

    state["step"] = "tg_spread_pick"
    state["pool"] = pool
    await set_fsm_state(platform_key("tg", tg_id), json.dumps(state))

    cards_count = int(spread.get("cards_count") or 3)
    await callback.answer("Колода снята ✨ Выбирай карты")
    text = (
        f"🔮 <b>{html.escape(spread['title'])}</b>\n\n"
        f"Доверься интуиции и выбери карты из колоды.\n"
        f"Выбрано <b>0 из {cards_count}</b>"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_pick_cards_kb(pool, allow_cancel=True),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:spread_pick:"))
async def cb_spread_pick(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tg_id = callback.from_user.id
    cid = (callback.data or "").split(":", 2)[-1]

    user = await get_user_by_tg(tg_id, strict=True)
    account_id = str((user or {}).get("account_id") or tg_id)
    lock_key = f"spread:{account_id}"

    if not await acquire_distributed_lock(lock_key, ttl=45):
        await callback.answer("Подожди секунду, обрабатываю выбор ✨")
        return

    try:
        raw = await get_fsm_state(platform_key("tg", tg_id))
        try:
            state = json.loads(raw) if raw else {}
        except Exception:
            state = {}

        if not isinstance(state, dict) or state.get("step") != "tg_spread_pick":
            await callback.answer("Сессия расклада истекла ✨", show_alert=True)
            await _show_tarot_menu(callback)
            return

        spread_key = str(state.get("spread_key") or "")
        spread = TAROT_SPREADS.get(spread_key)
        if not spread:
            await set_fsm_state(platform_key("tg", tg_id), "")
            await callback.answer("Расклад не найден", show_alert=True)
            await _show_tarot_menu(callback)
            return

        pool = [str(x) for x in (state.get("pool") or [])]
        drawn_cards = [str(x) for x in (state.get("drawn_cards") or [])]
        cards_count = int(spread.get("cards_count") or 3)
        cost = int(state.get("cost") or 0)
        new_balance = state.get("new_balance")
        state_account_id = str(state.get("account_id") or account_id)

        if cid not in pool:
            await callback.answer("Эта карта уже выбрана ✨")
            return

        pool.remove(cid)
        drawn_cards.append(cid)
        state["pool"] = pool
        state["drawn_cards"] = drawn_cards

        if len(drawn_cards) < cards_count:
            if not pool:
                db = get_tarot_db()
                remaining = [str(k) for k in db.keys() if str(k) not in drawn_cards]
                pool = random.sample(remaining, min(10, len(remaining)))
                state["pool"] = pool

            await set_fsm_state(platform_key("tg", tg_id), json.dumps(state))
            await callback.answer(f"Карта выбрана ({len(drawn_cards)}/{cards_count}) ✨")
            text = (
                f"🔮 <b>{html.escape(spread['title'])}</b>\n\n"
                f"Доверься интуиции и выбери карты из колоды.\n"
                f"Выбрано <b>{len(drawn_cards)} из {cards_count}</b>"
            )
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                text,
                reply_markup=_pick_cards_kb(pool, allow_cancel=False),
                message_id=callback.message.message_id,
            )
            return

        # Все карты выбраны — очищаем FSM и запускаем чтение
        await set_fsm_state(platform_key("tg", tg_id), "")
        await callback.answer("Все карты выбраны! Раскрываю знаки ✨")
        await start_dynamic_typing(callback.bot, callback.message.chat.id)

        try:
            positions = spread.get("positions") or []
            cards_block_lines = []
            card_names = []
            for idx, card_id in enumerate(drawn_cards):
                cdata = get_card_data(card_id)
                cname = cdata.get("name") or f"Аркан #{card_id}"
                card_names.append(cname)
                pos_label = positions[idx] if idx < len(positions) else f"Позиция {idx + 1}"
                cards_block_lines.append(f"{idx + 1}. {pos_label} — Карта: {cname}")

            skin = (user or {}).get("active_skin") or "olesya"
            name = (user or {}).get("first_name") or "Путник"
            birth = (user or {}).get("birth_date") or "не указана"

            prompt = (
                f"Ты проводишь сакральный расклад Таро «{spread['title']}» для пользователя {name} "
                f"(дата рождения: {birth}).\n"
                f"Выпавшие карты по позициям:\n" + "\n".join(cards_block_lines) + "\n\n"
                f"Сделай глубокий, точный и поддерживающий разбор каждой позиции и общий вывод-совет. "
                f"Пиши живым русским языком, без markdown-решёток и лишней воды (до 2500 символов)."
            )

            reading = await generate_text(
                prompt=prompt,
                skin=skin,
            )
            if not reading or not isinstance(reading, str):
                raise RuntimeError("AI returned empty response")

            unlocked = dict((user or {}).get("unlocked_cards") or {})
            for idx, card_id in enumerate(drawn_cards):
                unlocked[str(card_id)] = card_names[idx]

            history = list((user or {}).get("readings_history") or [])
            history.append(
                {
                    "section": spread_key,
                    "title": spread["title"],
                    "cards": card_names,
                    "summary": reading.strip()[:300],
                    "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                }
            )
            history = history[-10:]

            await update_tg_user(
                tg_id,
                {
                    "unlocked_cards": unlocked,
                    "rituals_count": int((user or {}).get("rituals_count") or 0) + 1,
                    "total_cards_received": int((user or {}).get("total_cards_received") or 0)
                    + len(drawn_cards),
                    "readings_history": history,
                },
            )

            if new_balance is None:
                new_balance = int((user or {}).get("balance") or 0)

            # Отправляем изображения выпавших карт альбомом (до 10 фото в media_group)
            media_items = []
            media_keys = []
            for idx, card_id in enumerate(drawn_cards[:10]):
                card_img_path = resolve_asset_path(f"{card_id}.jpeg")
                if not card_img_path:
                    continue
                asset_key = card_img_path.replace("\\", "/")
                cached_fid = await get_tg_file_id(asset_key)
                media_obj = cached_fid if cached_fid else FSInputFile(card_img_path)
                pos_label = positions[idx] if idx < len(positions) else f"Позиция {idx + 1}"
                cap = f"🃏 {idx + 1}. {card_names[idx]} — {pos_label}" if idx == 0 else f"🃏 {idx + 1}. {card_names[idx]}"
                media_items.append(InputMediaPhoto(media=media_obj, caption=cap[:1000]))
                media_keys.append((asset_key, cached_fid))

            if media_items:
                try:
                    sent_msgs = await callback.bot.send_media_group(
                        chat_id=callback.message.chat.id,
                        media=media_items,
                    )
                    for i, sent_m in enumerate(sent_msgs):
                        if sent_m.photo and i < len(media_keys) and not media_keys[i][1]:
                            await set_tg_file_id(media_keys[i][0], sent_m.photo[-1].file_id)
                except Exception as me:
                    logger.warning(f"Не удалось отправить альбом карт расклада: {me}")

            cards_header = "\n".join(f"• {html.escape(line)}" for line in cards_block_lines)
            full_text = (
                f"🔮 <b>{html.escape(spread['title'])}</b>\n\n"
                f"{cards_header}\n\n"
                f"{html.escape(reading.strip())}\n\n"
                f"⚡ Остаток энергии: <b>{new_balance} ✨</b>"
            )
            if len(full_text) > 3900:
                full_text = full_text[:3900] + "…"

            await callback.bot.send_message(
                chat_id=callback.message.chat.id,
                text=full_text,
                reply_markup=back_to_menu_kb(),
            )

            if spread.get("has_pdf") and drawn_cards:
                first_cid = str(drawn_cards[0])
                first_cdata = get_card_data(first_cid)
                await send_reading_pdf(
                    callback.bot,
                    callback.message.chat.id,
                    user_name=name,
                    birth_info=birth,
                    section_name=spread["title"],
                    text_content=reading.strip(),
                    character_name=skin,
                    card_id=first_cid,
                    card_name=card_names[0],
                    card_description=first_cdata.get("meaning") or first_cdata.get("description") or "",
                )
        except Exception as e:
            logger.error(f"Ошибка генерации расклада ({spread_key}, tg_id={tg_id}): {e}")
            if cost > 0 and state_account_id:
                await add_energy_by_account(state_account_id, cost)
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


@router.callback_query(F.data == "tg:spread_cancel")
async def cb_spread_cancel(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tg_id = callback.from_user.id
    raw = await get_fsm_state(platform_key("tg", tg_id))
    try:
        state = json.loads(raw) if raw else {}
    except Exception:
        state = {}

    refunded = False
    if isinstance(state, dict) and state.get("step") in ("tg_spread_cut", "tg_spread_pick"):
        drawn_cards = state.get("drawn_cards") or []
        cost = int(state.get("cost") or 0)
        if not drawn_cards and cost > 0:
            account_id = state.get("account_id")
            if not account_id:
                user = await get_user_by_tg(tg_id, strict=True)
                account_id = (user or {}).get("account_id")
            if account_id:
                await add_energy_by_account(str(account_id), cost)
                refunded = True
                await callback.answer(f"Расклад отменён, возвращено {cost} ✨")

    await set_fsm_state(platform_key("tg", tg_id), "")
    if not refunded:
        await callback.answer("Расклад отменён")
    await _show_tarot_menu(callback)
