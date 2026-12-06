"""Хендлеры пополнения энергии (ЮKassa, Lava.top и Telegram Stars) для Telegram-бота."""

from aiogram import F, Router
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)
from loguru import logger

from bots.tg.keyboards import back_to_menu_kb
from bots.tg.payments_provider import (
    ENERGY_TARIFFS,
    create_tg_lavatop_invoice,
    create_tg_yookassa_payment,
    is_lavatop_configured,
)
from bots.tg.ui import ghost_edit, resolve_asset_path
from database import (
    add_energy_by_account,
    get_user_by_tg,
    is_payment_processed,
    mark_payment_as_processed,
)

_STARS_PRICES: dict[str, int] = {
    "topup_tripwire": 75,
    "all": 220,
    "topup_5000": 350,
    "topup_10000": 700,
}
for _tariff_key, _stars_price in _STARS_PRICES.items():
    if _tariff_key in ENERGY_TARIFFS:
        ENERGY_TARIFFS[_tariff_key]["stars"] = _stars_price

router = Router(name="payments")


def _tariffs_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=t["label"], callback_data=f"tg:tariff:{k}")]
        for k, t in ENERGY_TARIFFS.items()
    ]
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def _methods_kb(tariff_key: str) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="🇷🇺 Карта РФ / СБП (ЮKassa)", callback_data=f"tg:pay_yk:{tariff_key}")],
    ]
    if is_lavatop_configured():
        rows.append(
            [InlineKeyboardButton(text="🌍 Зарубежная карта (Lava.top)", callback_data=f"tg:pay_lava:{tariff_key}")]
        )
    stars = (ENERGY_TARIFFS.get(tariff_key) or {}).get("stars")
    if stars:
        rows.append(
            [InlineKeyboardButton(text=f"⭐ Telegram Stars ({stars} ⭐)", callback_data=f"tg:pay_stars:{tariff_key}")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ Назад к тарифам", callback_data="tg:topup")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.callback_query(F.data == "tg:topup")
async def cb_topup_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    user = await get_user_by_tg(callback.from_user.id)
    balance = int((user or {}).get("balance") or 0)
    text = (
        f"💎 <b>Пополнение энергии</b>\n\n"
        f"Твой текущий баланс: <b>{balance} ✨</b>\n"
        f"Энергия общая для Telegram и ВКонтакте.\n\n"
        f"Выбери подходящий пакет:"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_tariffs_kb(),
        photo_path=resolve_asset_path("uslugi/tariffs.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:tariff:"))
async def cb_choose_method(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.message or not callback.bot:
        return

    tariff_key = (callback.data or "").split(":", 2)[-1]
    tariff = ENERGY_TARIFFS.get(tariff_key)
    if not tariff:
        return

    text = (
        f"💳 <b>Выбор способа оплаты</b>\n\n"
        f"Пакет: <b>{tariff['label']}</b>\n"
        f"Выбери удобную платёжную систему:"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_methods_kb(tariff_key),
        photo_path=resolve_asset_path("uslugi/tariffs.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:pay_yk:"))
async def cb_pay_yookassa(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tariff_key = (callback.data or "").split(":", 2)[-1]
    tariff = ENERGY_TARIFFS.get(tariff_key)
    if not tariff:
        await callback.answer("Тариф не найден", show_alert=True)
        return

    user = await get_user_by_tg(callback.from_user.id, strict=True)
    if not user or not user.get("account_id"):
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    await callback.answer("Создаю ссылку на оплату…")
    url = await create_tg_yookassa_payment(
        amount_rub=tariff["rub"],
        description=f"АНТИ-ТАР: {tariff['energy']} энергии",
        account_id=str(user["account_id"]),
        tg_id=callback.from_user.id,
        energy_amount=tariff["energy"],
    )
    if not url:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Не удалось создать платёж ЮKassa. Попробуй позже.",
            reply_markup=back_to_menu_kb(),
            message_id=callback.message.message_id,
        )
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"💳 Оплатить {tariff['rub']} ₽", url=url)],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🔗 <b>Счёт сформирован (ЮKassa)</b>\n\n"
        f"Пакет: <b>{tariff['label']}</b>\n"
        f"После оплаты энергия начислится автоматически в течение нескольких секунд.",
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:pay_lava:"))
async def cb_pay_lavatop(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tariff_key = (callback.data or "").split(":", 2)[-1]
    tariff = ENERGY_TARIFFS.get(tariff_key)
    if not tariff:
        await callback.answer("Тариф не найден", show_alert=True)
        return

    user = await get_user_by_tg(callback.from_user.id, strict=True)
    if not user or not user.get("account_id"):
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    await callback.answer("Создаю счёт Lava.top…")
    url = await create_tg_lavatop_invoice(
        tariff_key=tariff_key,
        account_id=str(user["account_id"]),
        tg_id=callback.from_user.id,
        energy_amount=tariff["energy"],
        email=user.get("email") or "",
    )
    if not url:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Оплата через Lava.top пока не настроена для этого пакета. Воспользуйся ЮKassa или попробуй позже.",
            reply_markup=_methods_kb(tariff_key),
            message_id=callback.message.message_id,
        )
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🌍 Перейти к оплате (Lava.top)", url=url)],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🌍 <b>Счёт сформирован (Lava.top)</b>\n\n"
        f"Пакет: <b>{tariff['label']}</b>\n"
        f"После оплаты энергия начислится автоматически.",
        reply_markup=kb,
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:pay_stars:"))
async def cb_pay_stars(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tariff_key = (callback.data or "").split(":", 2)[-1]
    tariff = ENERGY_TARIFFS.get(tariff_key)
    stars = (tariff or {}).get("stars")
    if not tariff or not stars:
        await callback.answer("Тариф не найден", show_alert=True)
        return

    user = await get_user_by_tg(callback.from_user.id, strict=True)
    if not user or not user.get("account_id"):
        await callback.answer("Профиль не найден, нажми /start", show_alert=True)
        return

    account_id = str(user["account_id"])
    tg_id = callback.from_user.id
    await callback.answer()

    try:
        await callback.bot.send_invoice(
            chat_id=callback.message.chat.id,
            title=f"Энергия АНТИ-ТАР: {tariff['energy']} ✨",
            description=(
                f"Пополнение баланса на {tariff['energy']} энергии ({tariff['label']}). "
                f"Энергия общая для Telegram и ВКонтакте."
            ),
            payload=f"stars:{tariff_key}:{account_id}:{tg_id}",
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label=f"{tariff['energy']} энергии", amount=int(stars))],
        )
    except Exception as e:
        logger.error(f"Failed to send Stars invoice for tg_id={tg_id}, tariff={tariff_key}: {e}")
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "⚠️ Не удалось выставить счёт в Telegram Stars. Попробуй позже.",
            reply_markup=_methods_kb(tariff_key),
            message_id=callback.message.message_id,
        )


@router.pre_checkout_query()
async def on_pre_checkout_query(pre_checkout_query: PreCheckoutQuery) -> None:
    await pre_checkout_query.answer(ok=True)


@router.message(F.successful_payment)
async def on_successful_payment(message: Message) -> None:
    sp = message.successful_payment
    if not sp or not message.from_user:
        return

    parts = (sp.invoice_payload or "").split(":")
    if len(parts) < 4 or parts[0] != "stars":
        logger.warning(f"Unexpected successful_payment payload: {sp.invoice_payload}")
        return

    tariff_key = parts[1]
    account_id = parts[2]
    tariff = ENERGY_TARIFFS.get(tariff_key)
    if not tariff:
        logger.error(f"Unknown tariff_key in Stars payment payload: {tariff_key}")
        return

    energy_amount = int(tariff["energy"])
    payment_id = f"stars_{sp.telegram_payment_charge_id}"

    if await is_payment_processed(payment_id):
        logger.warning(f"Stars payment {payment_id} already processed")
        return

    if await add_energy_by_account(account_id, energy_amount):
        await mark_payment_as_processed(payment_id)
        await message.answer(
            f"⭐ <b>Оплата через Telegram Stars прошла успешно!</b>\n\n"
            f"Начислено: <b>+{energy_amount} ✨</b>\n"
            f"Пакет: {tariff['label']}",
            reply_markup=back_to_menu_kb(),
        )
    else:
        logger.error(f"Failed to credit Stars payment {payment_id} for account_id={account_id}")
        await message.answer(
            "⚠️ Оплата получена, но не удалось начислить энергию автоматически. Обратись в поддержку.",
            reply_markup=back_to_menu_kb(),
        )
