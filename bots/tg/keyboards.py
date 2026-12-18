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
    """Подборка конкретных услуг под жизненную ситуацию в Telegram (от быстрого к глубокому)."""
    mapping = {
        "love": [
            [InlineKeyboardButton(text="⚡ Пауза или Конец (400 ✨)", callback_data="tg:spread:tarot_pause_end")],
            [InlineKeyboardButton(text="💍 Судьбоносная встреча (400 ✨)", callback_data="tg:spread:tarot_fiance")],
            [InlineKeyboardButton(text="👁 Отношение к Вам (500 ✨)", callback_data="tg:spread:tarot_attitude")],
            [InlineKeyboardButton(text="💔 Скучает ли партнер (700 ✨)", callback_data="tg:spread:tarot_misses")],
            [InlineKeyboardButton(text="🔮 Наше Будущее (800 ✨)", callback_data="tg:spread:tarot_future")],
            [InlineKeyboardButton(text="❤️ Моя Будущая Любовь (1000 ✨)", callback_data="tg:spread:tarot_future_love")],
            [InlineKeyboardButton(text="🔥 Сексуальность и Страсть (1000 ✨)", callback_data="tg:svc:sex")],
            [InlineKeyboardButton(text="💖 Наши Отношения VIP (1900 ✨)", callback_data="tg:spread:tarot_relationship")],
        ],
        "money": [
            [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
            [InlineKeyboardButton(text="❄️ Прогноз на сезон (800 ✨)", callback_data="tg:spread:tarot_winter")],
            [InlineKeyboardButton(text="💰 Денежный поток (900 ✨)", callback_data="tg:svc:money")],
            [InlineKeyboardButton(text="🎨 Калейдоскоп событий (1200 ✨)", callback_data="tg:spread:tarot_kaleidoscope")],
            [InlineKeyboardButton(text="🌟 Путь Души (1200 ✨)", callback_data="tg:svc:final")],
            [InlineKeyboardButton(text="⏳ Хроно-прогноз", callback_data="tg:chrono")],
            [InlineKeyboardButton(text="👑 Новое Я VIP (2900 ✨)", callback_data="tg:spread:tarot_new_me")],
        ],
        "choice": [
            [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
            [InlineKeyboardButton(text="🌙 Сонник (разбор сна)", callback_data="tg:dream")],
            [InlineKeyboardButton(text="🔮 Спроси у звезд (500 ✨)", callback_data="tg:oracle")],
            [InlineKeyboardButton(text="🃏 Анти-Таро (500 ✨)", callback_data="tg:antitaro")],
            [InlineKeyboardButton(text="🏺 Оракул Египта", callback_data="tg:egyptian_oracle")],
            [InlineKeyboardButton(text="🌑 Теневой Оракул", callback_data="tg:shadow_oracle")],
            [InlineKeyboardButton(text="📜 Славянский Чарослов", callback_data="tg:charoslov")],
        ],
        "self": [
            [InlineKeyboardButton(text="🌑 Теневая сторона (700 ✨)", callback_data="tg:svc:shadow")],
            [InlineKeyboardButton(text="✋ Хиромантия (по ладони)", callback_data="tg:palmistry")],
            [InlineKeyboardButton(text="👁 Окуломантия (по глазу)", callback_data="tg:oculomancy")],
            [InlineKeyboardButton(text="🧭 Карма-Навигатор", callback_data="tg:karma")],
            [InlineKeyboardButton(text="🐺 Тотем-Проводник", callback_data="tg:totem")],
            [InlineKeyboardButton(text="🗺 Астро-Карты", callback_data="tg:astro_geo")],
            [InlineKeyboardButton(text="✨ Сигил-Мастер (талисман)", callback_data="tg:sigil")],
            [InlineKeyboardButton(text="⚗️ Цифровой Алхимик", callback_data="tg:alchemist")],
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
