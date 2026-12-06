"""Inline-клавиатуры для Telegram-бота АНТИ-ТАР (компактная иерархия)."""

import os
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo


def main_menu_kb(*, is_vk_linked: bool) -> InlineKeyboardMarkup:
    """Компактное главное меню Telegram-бота."""
    tma_url = os.getenv("TG_TMA_URL", "https://antitar.vercel.app/tma/").strip()
    rows = [
        [
            InlineKeyboardButton(text="✨ Открыть Mini App", web_app=WebAppInfo(url=tma_url)),
        ],
        [
            InlineKeyboardButton(text="🃏 Карта дня", callback_data="tg:card_of_day"),
            InlineKeyboardButton(text="🔮 Каталог и Услуги", callback_data="tg:catalog"),
        ],
        [
            InlineKeyboardButton(text="👤 Мой профиль", callback_data="tg:profile"),
            InlineKeyboardButton(text="📖 Гримуар", callback_data="tg:grimoire"),
        ],
        [
            InlineKeyboardButton(text="💎 Энергия и VIP", callback_data="tg:wallet"),
            InlineKeyboardButton(text="🤝 Круг и Помощь", callback_data="tg:community"),
        ],
    ]
    if not is_vk_linked:
        rows.append(
            [InlineKeyboardButton(text="🔗 Привязать аккаунт VK", callback_data="tg:link_info")]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def catalog_hub_kb() -> InlineKeyboardMarkup:
    """Подменю-хаб «Каталог и Услуги»."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🎴 Расклады Таро", callback_data="tg:tarot_menu")],
            [InlineKeyboardButton(text="🌌 Натальные разборы и PDF", callback_data="tg:services")],
            [InlineKeyboardButton(text="✋ Тайные знания (Ладонь, Сонник, Оракул)", callback_data="tg:mystic")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def wallet_hub_kb() -> InlineKeyboardMarkup:
    """Подменю-хаб «Энергия и VIP»."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💳 Пополнить энергию", callback_data="tg:topup")],
            [InlineKeyboardButton(text="👑 VIP и Натальная карта", callback_data="tg:vip_store")],
            [
                InlineKeyboardButton(text="🎁 Бонус дня", callback_data="tg:daily_bonus"),
                InlineKeyboardButton(text="🎟 Промокод", callback_data="tg:promo"),
            ],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def community_hub_kb() -> InlineKeyboardMarkup:
    """Подменю-хаб «Круг и Помощь»."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👥 Мой круг (Рефералы)", callback_data="tg:referral")],
            [
                InlineKeyboardButton(text="📖 Гид", callback_data="tg:guide"),
                InlineKeyboardButton(text="📞 Поддержка", callback_data="tg:support"),
            ],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def back_to_menu_kb() -> InlineKeyboardMarkup:
    """Кнопка возврата в главное меню."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")]
        ]
    )
