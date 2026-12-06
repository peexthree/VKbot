"""Хендлеры пополнения энергии (ЮKassa и Lava.top) для Telegram-бота."""

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from bots.tg.keyboards import back_to_menu_kb
from bots.tg.payments_provider import (
    ENERGY_TARIFFS,
    create_tg_lavatop_invoice,
    create_tg_yookassa_payment,
    is_lavatop_configured,
)
from bots.tg.ui import ghost_edit
from database import get_user_by_tg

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
