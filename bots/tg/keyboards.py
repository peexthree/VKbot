"""Inline-клавиатуры для Telegram-бота АНТИ-ТАР (компактная иерархия)."""

import os
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo


def get_tg_channel_url() -> str:
    """Возвращает URL официального Telegram-канала АНТИ-ТАР."""
    return os.getenv("TG_CHANNEL_URL", "https://t.me/antitar_channel").strip()


def build_tma_url(view: str = "", tab: str = "") -> str:
    """Возвращает URL Mini App с опциональным сфокусированным разделом."""
    base = os.getenv("TG_TMA_URL", "https://antitar.vercel.app/tma/").strip()
    params = []
    if view:
        params.append(f"view={view}")
    if tab:
        params.append(f"tab={tab}")
    if not params:
        return base
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}{'&'.join(params)}"


def main_menu_kb(*, is_vk_linked: bool) -> InlineKeyboardMarkup:
    """Компактное главное меню Telegram-бота."""
    rows = [
        [
            InlineKeyboardButton(text="🃏 Карта дня", callback_data="tg:card_of_day"),
            InlineKeyboardButton(text="🔮 Каталог и Услуги", callback_data="tg:catalog"),
        ],
        [
            InlineKeyboardButton(text="👤 Мой профиль", callback_data="tg:profile"),
            InlineKeyboardButton(text="📖 Гримуар", web_app=WebAppInfo(url=build_tma_url("grimoire"))),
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
            [InlineKeyboardButton(text="📢 Канал АНТИ-ТАР", url=get_tg_channel_url())],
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
