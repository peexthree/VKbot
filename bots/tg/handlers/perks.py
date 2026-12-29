"""VIP-магазин, Полная Натальная Карта, ежедневный бонус и промокоды в Telegram-боте."""

import datetime
import json
from typing import Optional

from aiogram import F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from bots.tg.keyboards import back_to_menu_kb, get_tg_channel_url
from bots.tg.profile_utils import compute_daily_streak_update
from bots.tg.ui import ghost_edit, resolve_asset_path
from cache import (
    acquire_distributed_lock,
    get_fsm_state,
    platform_key,
    release_distributed_lock,
    set_fsm_state,
)
from database import (
    add_energy_by_account,
    call_rpc,
    get_user_by_tg,
    spend_user_balance_by_account,
    update_tg_user,
)

router = Router(name="perks")

VIP_COST = 5900
FULL_CHART_COST = 3000
_STEP_PROMO = "tg_waiting_promo_code"
_SOFT_ERROR = "Звёзды сегодня туманны, попробуй через минуту."


class _WaitingPromoFilter(BaseFilter):
    """Фильтр Redis FSM для ожидания ввода промокода."""

    async def __call__(self, message: Message) -> bool:
        if not message.from_user or not message.text:
            return False
        if message.text.startswith("/"):
            return False
        raw = await get_fsm_state(platform_key("tg", message.from_user.id))
        if not raw:
            return False
        try:
            state = json.loads(raw)
            return state.get("step") == _STEP_PROMO
        except Exception:
            return False


def _parse_vip_expiry(user: Optional[dict]) -> Optional[datetime.datetime]:
    """Возвращает datetime истечения VIP-доступа (UTC) или None."""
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


def _has_full_chart(user: Optional[dict]) -> bool:
    """Проверяет, открыта ли Полная Натальная Карта."""
    if not user:
        return False
    purchased = user.get("purchased_sections") or {}
    return bool(user.get("has_full_chart") or (isinstance(purchased, dict) and purchased.get("all")))


def _vip_store_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👑 VIP-Доступ 30 дней (5900 ✨)", callback_data="tg:buy_vip")],
            [InlineKeyboardButton(text="🔮 Полная Натальная Карта (3000 ✨)", callback_data="tg:buy_full_chart")],
            [InlineKeyboardButton(text="🎟 Ввести промокод", callback_data="tg:promo")],
            [InlineKeyboardButton(text="🎁 Ежедневный бонус", callback_data="tg:daily_bonus")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _store_back_kb(*, include_topup: bool = False) -> InlineKeyboardMarkup:
    rows = []
    if include_topup:
        rows.append([InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup")])
    rows.append([InlineKeyboardButton(text="⬅️ Назад в VIP-магазин", callback_data="tg:vip_store")])
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.callback_query(F.data == "tg:vip_store")
async def cb_vip_store(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")

    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            _SOFT_ERROR,
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    balance = int(user.get("balance") or 0)
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    expires_at = _parse_vip_expiry(user)
    if expires_at and expires_at > now_utc:
        vip_status = f"✅ Активен до <b>{expires_at.strftime('%d.%m.%Y %H:%M UTC')}</b>"
    else:
        vip_status = "⚪ Не активен"

    full_chart_status = "✅ Открыта" if _has_full_chart(user) else "⚪ Не открыта"

    text = (
        f"👑 <b>VIP-Пространство и Привилегии</b>\n\n"
        f"⚡ Твой баланс: <b>{balance} ✨</b>\n"
        f"👑 VIP-доступ: {vip_status}\n"
        f"🔮 Полная Натальная Карта: {full_chart_status}\n\n"
        f"Выбери привилегию или забери ежедневную награду:"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_vip_store_kb(),
        photo_path=resolve_asset_path("uslugi/VIPTOP.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:buy_vip")
async def cb_buy_vip(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user or not user.get("account_id"):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            _SOFT_ERROR,
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"vip:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⏳ Операция уже выполняется, подожди пару секунд.",
            reply_markup=_store_back_kb(),
            message_id=callback.message.message_id,
        )
        return

    try:
        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        new_balance = await spend_user_balance_by_account(account_id, VIP_COST)
        if new_balance is None:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                (
                    f"✨ Недостаточно энергии для оформления <b>VIP-Доступа</b>.\n"
                    f"Стоимость: <b>{VIP_COST} ✨</b>."
                ),
                reply_markup=_store_back_kb(include_topup=True),
                message_id=callback.message.message_id,
            )
            return

        now_utc = datetime.datetime.now(datetime.timezone.utc)
        current_exp = _parse_vip_expiry(fresh_user)
        base_dt = max(now_utc, current_exp) if current_exp else now_utc
        expires_at = base_dt + datetime.timedelta(days=30)

        raw_purchased = fresh_user.get("purchased_sections")
        purchased = dict(raw_purchased) if isinstance(raw_purchased, dict) else {}
        purchased["all"] = True

        skins = list(fresh_user.get("purchased_skins") or ["olesya"])
        if "saint_germain" not in skins:
            skins.append("saint_germain")

        try:
            updated = await update_tg_user(
                tg_id,
                {
                    "vip_unlimited_expires_at": expires_at.isoformat(),
                    "has_full_chart": True,
                    "purchased_sections": purchased,
                    "purchased_skins": skins,
                    "used_skins_count": len(skins),
                    "is_subscribed": True,
                },
            )
        except Exception as e:
            logger.error(f"Ошибка активации VIP для tg_id={tg_id}: {e}")
            updated = None

        if not updated:
            await add_energy_by_account(account_id, VIP_COST)
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                _SOFT_ERROR,
                reply_markup=_store_back_kb(),
                message_id=callback.message.message_id,
            )
            return

        logger.success(f"VIP-доступ на 30 дней активирован для tg_id={tg_id} (account_id={account_id})")
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            (
                f"👑 <b>VIP-Доступ активирован!</b>\n\n"
                f"• Срок действия: до <b>{expires_at.strftime('%d.%m.%Y %H:%M UTC')}</b>\n"
                f"• Безлимит на ИИ-Сонник и Хиромантию\n"
                f"• Вечный доступ к Полной Натальной Карте\n"
                f"• Проводник <b>Граф Сен-Жермен</b> и «Шёпот звёзд» открыты\n\n"
                f"Списано: <b>{VIP_COST} ✨</b>\n"
                f"Остаток баланса: <b>{new_balance} ✨</b>"
            ),
            reply_markup=_store_back_kb(),
            message_id=callback.message.message_id,
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:buy_full_chart")
async def cb_buy_full_chart(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user or not user.get("account_id"):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            _SOFT_ERROR,
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"fullchart:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⏳ Операция уже выполняется, подожди пару секунд.",
            reply_markup=_store_back_kb(),
            message_id=callback.message.message_id,
        )
        return

    try:
        fresh_user = await get_user_by_tg(tg_id) or user
        if _has_full_chart(fresh_user):
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                "🔮 <b>Полная Натальная Карта</b> уже открыта на твоём аккаунте!",
                reply_markup=_store_back_kb(),
                message_id=callback.message.message_id,
            )
            return

        new_balance = await spend_user_balance_by_account(account_id, FULL_CHART_COST)
        if new_balance is None:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                (
                    f"✨ Недостаточно энергии для открытия <b>Полной Натальной Карты</b>.\n"
                    f"Стоимость: <b>{FULL_CHART_COST} ✨</b>."
                ),
                reply_markup=_store_back_kb(include_topup=True),
                message_id=callback.message.message_id,
            )
            return

        raw_purchased = fresh_user.get("purchased_sections")
        purchased = dict(raw_purchased) if isinstance(raw_purchased, dict) else {}
        purchased["all"] = True

        try:
            updated = await update_tg_user(
                tg_id,
                {
                    "has_full_chart": True,
                    "purchased_sections": purchased,
                },
            )
        except Exception as e:
            logger.error(f"Ошибка покупки Полной Натальной Карты для tg_id={tg_id}: {e}")
            updated = None

        if not updated:
            await add_energy_by_account(account_id, FULL_CHART_COST)
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                _SOFT_ERROR,
                reply_markup=_store_back_kb(),
                message_id=callback.message.message_id,
            )
            return

        logger.success(f"Полная Натальная Карта открыта для tg_id={tg_id} (account_id={account_id})")
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            (
                f"🔮 <b>Полная Натальная Карта открыта!</b>\n\n"
                f"Все основные разделы натального разбора теперь доступны бесплатно.\n"
                f"Списано: <b>{FULL_CHART_COST} ✨</b>\n"
                f"Остаток баланса: <b>{new_balance} ✨</b>"
            ),
            reply_markup=_store_back_kb(),
            message_id=callback.message.message_id,
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:daily_bonus")
async def cb_daily_bonus(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id)
    if not user or not user.get("account_id"):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            _SOFT_ERROR,
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    today_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    if user.get("last_daily_bonus_date") == today_utc:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "🎁 Ты уже забрал ежедневный бонус сегодня.\nВозвращайся завтра за новой порцией энергии!",
            reply_markup=_store_back_kb(),
            message_id=callback.message.message_id,
        )
        return

    account_id = str(user["account_id"])
    lock_key = f"daily:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⏳ Бонус уже начисляется, подожди пару секунд.",
            reply_markup=_store_back_kb(),
            message_id=callback.message.message_id,
        )
        return

    try:
        fresh_user = await get_user_by_tg(tg_id, strict=True) or user
        if fresh_user.get("last_daily_bonus_date") == today_utc:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                "🎁 Ты уже забрал ежедневный бонус сегодня.\nВозвращайся завтра за новой порцией энергии!",
                reply_markup=_store_back_kb(),
                message_id=callback.message.message_id,
            )
            return

        new_streak, today_str, streak_changed = compute_daily_streak_update(fresh_user)
        streak_for_bonus = max(int(fresh_user.get("visit_streak") or 0), new_streak - 1 if streak_changed else new_streak)
        bonus = 50 + min(streak_for_bonus, 7) * 10

        user_updates: dict = {"last_daily_bonus_date": today_utc}
        if streak_changed:
            user_updates["last_active_date"] = today_str
            user_updates["visit_streak"] = new_streak

        saved = await update_tg_user(tg_id, user_updates)
        if not saved:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                _SOFT_ERROR,
                reply_markup=_store_back_kb(),
                message_id=callback.message.message_id,
            )
            return

        added = await add_energy_by_account(account_id, bonus)
        if not added:
            await update_tg_user(tg_id, {"last_daily_bonus_date": fresh_user.get("last_daily_bonus_date") or ""})
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                _SOFT_ERROR,
                reply_markup=_store_back_kb(),
                message_id=callback.message.message_id,
            )
            return

        logger.info(f"Ежедневный бонус +{bonus} ✨ выдан tg_id={tg_id}, streak={new_streak}")
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            (
                f"🎁 <b>Ежедневный бонус получен!</b>\n\n"
                f"Начислено: <b>+{bonus} ✨</b>\n"
                f"Серия визитов: <b>{new_streak}</b>\n\n"
                f"Заходи завтра, чтобы увеличить награду!"
            ),
            reply_markup=_store_back_kb(),
            message_id=callback.message.message_id,
        )
    finally:
        await release_distributed_lock(lock_key)


@router.callback_query(F.data == "tg:promo")
async def cb_promo_prompt(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), json.dumps({"step": _STEP_PROMO}), ttl=600)
    promo_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Канал с промокодами", url=get_tg_channel_url())],
            [InlineKeyboardButton(text="⬅️ Назад в VIP-магазин", callback_data="tg:vip_store")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🎟 <b>Активация промокода</b>\n\n"
        "Отправь промокод ответным сообщением.\n"
        "💡 <i>Новые тайные шифры на энергию выходят в нашем Telegram-канале!</i>",
        reply_markup=promo_kb,
        message_id=callback.message.message_id,
    )


@router.message(_WaitingPromoFilter())
async def msg_promo_code(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    tg_id = message.from_user.id
    await set_fsm_state(platform_key("tg", tg_id), "")
    code = message.text.strip().upper()
    if not code:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "⚠️ Промокод не может быть пустым.",
            reply_markup=_store_back_kb(),
        )
        return

    user = await get_user_by_tg(tg_id)
    if not user:
        await ghost_edit(
            message.bot,
            message.chat.id,
            _SOFT_ERROR,
            reply_markup=back_to_menu_kb(),
        )
        return

    from bots.tg.profile_utils import redeem_promo_for_tg_user

    promo_res = await redeem_promo_for_tg_user(tg_id, user, code)
    if promo_res.get("ok"):
        reward = int(promo_res.get("reward") or 0)
        text = (
            f"🎟 <b>Промокод активирован!</b>\n\n"
            f"Матрица приняла ключ и начислила <b>+{reward} ✨</b>."
        )
    else:
        text = f"⚠️ {promo_res.get('message') or 'Не удалось активировать промокод.'}"

    await ghost_edit(
        message.bot,
        message.chat.id,
        text,
        reply_markup=_store_back_kb(),
    )


NY2027_GIFT_AMOUNT = 2027


@router.callback_query(F.data == "tg:ny2027_gift")
async def cb_ny2027_gift(callback: CallbackQuery) -> None:
    """Единоразовое получение новогоднего подарка +2027 энергии по кнопке."""
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    user = await get_user_by_tg(tg_id, strict=True)
    if not user:
        await callback.answer("⚠️ Профиль не найден. Нажми /start и попробуй снова.", show_alert=True)
        return

    account_id = str(user.get("account_id") or f"tg_{tg_id}")
    lock_key = f"ny2027_gift:{account_id}"
    if not await acquire_distributed_lock(lock_key, ttl=15):
        await callback.answer("⏳ Подарок уже зачисляется...", show_alert=False)
        return

    try:
        fresh = await get_user_by_tg(tg_id, strict=True) or user
        purchased = dict(fresh.get("purchased_sections") or {})
        if purchased.get("ny2027_gift_claimed"):
            await callback.answer(
                f"🎄 Ты уже забрал(а) свой новогодний подарок +{NY2027_GIFT_AMOUNT} ✨!",
                show_alert=True,
            )
            return

        now_utc = datetime.datetime.now(datetime.timezone.utc)
        purchased["ny2027_gift_claimed"] = True
        purchased["ny2027_gift_claimed_at"] = now_utc.isoformat()

        credited = False
        if fresh.get("account_id"):
            credited = await add_energy_by_account(str(fresh["account_id"]), NY2027_GIFT_AMOUNT)
        if not credited:
            new_bal = int(fresh.get("balance") or 0) + NY2027_GIFT_AMOUNT
            updated = await update_tg_user(
                tg_id,
                {
                    "balance": new_bal,
                    "purchased_sections": purchased,
                    "last_active_date": now_utc.date().isoformat(),
                },
            )
            if not updated:
                await callback.answer(_SOFT_ERROR, show_alert=True)
                return
            final_balance = int(updated.get("balance") or new_bal)
        else:
            updated = await update_tg_user(
                tg_id,
                {
                    "purchased_sections": purchased,
                    "last_active_date": now_utc.date().isoformat(),
                },
            )
            after = await get_user_by_tg(tg_id, strict=True) or updated or fresh
            final_balance = int(after.get("balance") or (int(fresh.get("balance") or 0) + NY2027_GIFT_AMOUNT))

        await callback.answer(f"🎄 +{NY2027_GIFT_AMOUNT} ✨ зачислено!", show_alert=False)
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔮 Открыть расклады Таро", callback_data="tg:tarot_menu")],
                [InlineKeyboardButton(text="🃏 Вытянуть Карту дня", callback_data="tg:card_of_day")],
                [InlineKeyboardButton(text="🏠 В главное меню", callback_data="tg:menu")],
            ]
        )
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            f"🎄✨ <b>Новогодний подарок получен!</b>\n\n"
            f"На твой счёт зачислено <b>+{NY2027_GIFT_AMOUNT} ✨ энергии</b>.\n"
            f"⚡ Текущий баланс: <b>{final_balance} ✨</b>\n\n"
            f"С наступающим 2027 годом! Используй энергию на любой расклад, прогноз или разбор 💫",
            reply_markup=kb,
            message_id=callback.message.message_id,
        )
        logger.success(f"🎄 NY2027 gift claimed: tg_id={tg_id} +{NY2027_GIFT_AMOUNT} energy")
    except Exception as e:
        logger.error(f"NY2027 gift claim failed for tg_id={tg_id}: {e}")
        await callback.answer(_SOFT_ERROR, show_alert=True)
    finally:
        await release_distributed_lock(lock_key)
