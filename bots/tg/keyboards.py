"""Inline-клавиатуры для Telegram-бота АНТИ-ТАР (компактная иерархия)."""

import os
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo


def get_tg_channel_url() -> str:
    """Возвращает URL официального Telegram-канала АНТИ-ТАР."""
    return os.getenv("TG_CHANNEL_URL", "https://t.me/antitar_channel").strip()


def build_tma_url(view: str = "", tab: str = "") -> str:
    """Возвращает URL Mini App с опциональным сфокусированным разделом."""
    base = os.getenv("TG_TMA_URL", "https://antitar.ru/tma/").strip()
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
            InlineKeyboardButton(text="📖 Мои расклады", web_app=WebAppInfo(url=build_tma_url("grimoire"))),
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
            [InlineKeyboardButton(text="🎯 Подобрать по моей ситуации", callback_data="tg:situation_menu")],
            [InlineKeyboardButton(text="🎴 Расклады Таро", callback_data="tg:tarot_menu")],
            [InlineKeyboardButton(text="🌌 Прогноз судьбы и PDF", callback_data="tg:services")],
            [InlineKeyboardButton(text="👁 По фото, ладони и снам", callback_data="tg:mystic")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def situation_menu_kb() -> InlineKeyboardMarkup:
    """Навигатор подбора услуг по жизненной ситуации в Telegram."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❤️ Отношения и любовь", callback_data="tg:situation:love")],
            [InlineKeyboardButton(text="💼 Работа, деньги и дела", callback_data="tg:situation:money")],
            [InlineKeyboardButton(text="🤔 Сложный выбор и совет", callback_data="tg:situation:choice")],
            [InlineKeyboardButton(text="✨ Познать себя и судьбу", callback_data="tg:situation:self")],
            [
                InlineKeyboardButton(text="⬅️ В каталог", callback_data="tg:catalog"),
                InlineKeyboardButton(text="🏠 В меню", callback_data="tg:menu"),
            ],
        ]
    )


def situation_items_kb(topic: str) -> InlineKeyboardMarkup:
    """Подборка услуг под конкретную жизненную ситуацию в Telegram."""
    mapping = {
        "love": [
            [InlineKeyboardButton(text="🎴 Расклады Таро на отношения", callback_data="tg:tarot_menu")],
            [InlineKeyboardButton(text="🌌 Совместимость и PDF-разборы", callback_data="tg:services")],
            [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
            [InlineKeyboardButton(text="👁 По фото, ладони и снам", callback_data="tg:mystic")],
        ],
        "money": [
            [InlineKeyboardButton(text="🌌 Денежный поток и прогноз судьбы", callback_data="tg:services")],
            [InlineKeyboardButton(text="🎴 Расклады Таро", callback_data="tg:tarot_menu")],
            [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
        ],
        "choice": [
            [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
            [InlineKeyboardButton(text="🎴 Расклады Таро", callback_data="tg:tarot_menu")],
            [InlineKeyboardButton(text="👁 Оракулы и Сонник", callback_data="tg:mystic")],
            [InlineKeyboardButton(text="🃏 Бесплатная Карта дня", callback_data="tg:card_of_day")],
        ],
        "self": [
            [InlineKeyboardButton(text="👁 По фото, ладони и снам", callback_data="tg:mystic")],
            [InlineKeyboardButton(text="🌌 Натальная карта и прогноз судьбы", callback_data="tg:services")],
            [InlineKeyboardButton(text="🎴 Глубокие расклады Таро", callback_data="tg:tarot_menu")],
        ],
    }
    rows = list(mapping.get(topic, mapping["choice"]))
    rows.append(
        [
            InlineKeyboardButton(text="⬅️ К темам", callback_data="tg:situation_menu"),
            InlineKeyboardButton(text="🏠 В меню", callback_data="tg:menu"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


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
