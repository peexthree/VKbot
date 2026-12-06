"""Inline-клавиатуры для Telegram-бота АНТИ-ТАР."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_kb(*, is_vk_linked: bool) -> InlineKeyboardMarkup:
    """Главное меню Telegram-бота."""
    rows = [
        [
            InlineKeyboardButton(text="🃏 Карта дня", callback_data="tg:card_of_day"),
            InlineKeyboardButton(text="🔮 Расклады Таро", callback_data="tg:tarot_menu"),
        ],
        [
            InlineKeyboardButton(text="🌌 Услуги и PDF", callback_data="tg:services"),
            InlineKeyboardButton(text="✋ Тайные знания", callback_data="tg:mystic"),
        ],
        [
            InlineKeyboardButton(text="🎭 Зал пророков", callback_data="tg:skins"),
            InlineKeyboardButton(text="📖 Гримуар", callback_data="tg:grimoire"),
        ],
        [
            InlineKeyboardButton(text="✨ Профиль", callback_data="tg:profile"),
            InlineKeyboardButton(text="⚙️ Настройки", callback_data="tg:settings"),
        ],
        [
            InlineKeyboardButton(text="👑 VIP и Бонусы", callback_data="tg:vip_store"),
            InlineKeyboardButton(text="👥 Мой круг", callback_data="tg:referral"),
        ],
        [
            InlineKeyboardButton(text="📖 Гид", callback_data="tg:guide"),
            InlineKeyboardButton(text="📞 Поддержка", callback_data="tg:support"),
        ],
        [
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
