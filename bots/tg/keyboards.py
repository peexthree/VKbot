"""Inline-клавиатуры для Telegram-бота АНТИ-ТАР."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_kb(*, is_vk_linked: bool) -> InlineKeyboardMarkup:
    """Главное меню Telegram-бота."""
    rows = [
        [
            InlineKeyboardButton(text="🃏 Карта дня", callback_data="tg:card_of_day"),
            InlineKeyboardButton(text="🔮 Расклад Таро", callback_data="tg:tarot_menu"),
        ],
        [
            InlineKeyboardButton(text="✨ Профиль и Баланс", callback_data="tg:profile"),
            InlineKeyboardButton(text="💎 Пополнить энергию", callback_data="tg:topup"),
        ],
    ]
    if not is_vk_linked:
        rows.append(
            [InlineKeyboardButton(text="🔗 Привязать аккаунт VK", callback_data="tg:link_info")]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_to_menu_kb() -> InlineKeyboardMarkup:
    """Кнопка возврата в главное меню."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")]
        ]
    )
