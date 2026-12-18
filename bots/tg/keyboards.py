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
            InlineKeyboardButton(text="🎯 Подобрать услугу", callback_data="tg:situation_menu"),
        ],
        [
            InlineKeyboardButton(text="🔮 Все услуги", callback_data="tg:catalog"),
            InlineKeyboardButton(text="📖 Мои расклады", web_app=WebAppInfo(url=build_tma_url("grimoire"))),
        ],
        [
            InlineKeyboardButton(text="👤 Мой профиль", callback_data="tg:profile"),
            InlineKeyboardButton(text="💎 Энергия и VIP", callback_data="tg:wallet"),
        ],
        [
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


def situation_sub_kb(topic: str) -> InlineKeyboardMarkup:
    """Шаг 2 дерева в Telegram: уточняющий вопрос по выбранной теме."""
    sub_questions = {
        "love": [
            [InlineKeyboardButton(text="⚡ Пауза, ссора или расставание", callback_data="tg:sit_res:love_crisis")],
            [InlineKeyboardButton(text="👀 Его/её чувства, мысли и планы", callback_data="tg:sit_res:love_feelings")],
            [InlineKeyboardButton(text="💍 Поиск любви / будущая встреча", callback_data="tg:sit_res:love_search")],
            [InlineKeyboardButton(text="🔥 Страсть, близость, совместимость", callback_data="tg:sit_res:love_passion")],
        ],
        "money": [
            [InlineKeyboardButton(text="💰 Деньги и финансовый рост", callback_data="tg:sit_res:money_flow")],
            [InlineKeyboardButton(text="📅 Что ждёт в ближайшее время", callback_data="tg:sit_res:money_forecast")],
            [InlineKeyboardButton(text="🌟 Предназначение и перемены", callback_data="tg:sit_res:money_path")],
        ],
        "choice": [
            [InlineKeyboardButton(text="⚖️ Да / Нет · Стоит ли делать?", callback_data="tg:sit_res:choice_yesno")],
            [InlineKeyboardButton(text="⚡ Нужен быстрый совет на сейчас", callback_data="tg:sit_res:choice_fast")],
            [InlineKeyboardButton(text="🌙 Приснился необычный сон", callback_data="tg:sit_res:choice_dream")],
            [InlineKeyboardButton(text="🏺 Глубокий знак от оракулов", callback_data="tg:sit_res:choice_oracles")],
        ],
        "self": [
            [InlineKeyboardButton(text="✋ Разбор по фото ладони или глаз", callback_data="tg:sit_res:self_photo")],
            [InlineKeyboardButton(text="🧭 Карма, характер, скрытые грани", callback_data="tg:sit_res:self_karma")],
            [InlineKeyboardButton(text="🗺 Астрология и личный талисман", callback_data="tg:sit_res:self_astro")],
        ],
    }
    rows = list(sub_questions.get(topic, sub_questions["choice"]))
    rows.append(
        [
            InlineKeyboardButton(text="⬅️ К темам", callback_data="tg:situation_menu"),
            InlineKeyboardButton(text="🏠 В меню", callback_data="tg:menu"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def situation_result_kb(branch: str) -> InlineKeyboardMarkup:
    """Шаг 3 дерева в Telegram: 1-3 точные услуги под ответ пользователя."""
    branches = {
        "love_crisis": (
            "love",
            [
                [InlineKeyboardButton(text="⚡ Пауза или Конец (400 ✨)", callback_data="tg:spread:tarot_pause_end")],
                [InlineKeyboardButton(text="💔 Скучает ли партнер (700 ✨)", callback_data="tg:spread:tarot_misses")],
            ],
        ),
        "love_feelings": (
            "love",
            [
                [InlineKeyboardButton(text="👁 Отношение к Вам (500 ✨)", callback_data="tg:spread:tarot_attitude")],
                [InlineKeyboardButton(text="🔮 Наше Будущее (800 ✨)", callback_data="tg:spread:tarot_future")],
                [InlineKeyboardButton(text="💖 Наши Отношения VIP (1900 ✨)", callback_data="tg:spread:tarot_relationship")],
            ],
        ),
        "love_search": (
            "love",
            [
                [InlineKeyboardButton(text="💍 Судьбоносная встреча (400 ✨)", callback_data="tg:spread:tarot_fiance")],
                [InlineKeyboardButton(text="❤️ Моя Будущая Любовь (1000 ✨)", callback_data="tg:spread:tarot_future_love")],
            ],
        ),
        "love_passion": (
            "love",
            [
                [InlineKeyboardButton(text="🔥 Сексуальность и Страсть (1000 ✨)", callback_data="tg:svc:sex")],
                [InlineKeyboardButton(text="💖 Наши Отношения VIP (1900 ✨)", callback_data="tg:spread:tarot_relationship")],
            ],
        ),
        "money_flow": (
            "money",
            [
                [InlineKeyboardButton(text="💰 Денежный поток (900 ✨)", callback_data="tg:svc:money")],
                [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
            ],
        ),
        "money_forecast": (
            "money",
            [
                [InlineKeyboardButton(text="⏳ Хроно-прогноз (700 ✨)", callback_data="tg:chrono")],
                [InlineKeyboardButton(text="❄️ Прогноз на сезон (800 ✨)", callback_data="tg:spread:tarot_winter")],
                [InlineKeyboardButton(text="🎨 Калейдоскоп событий (1200 ✨)", callback_data="tg:spread:tarot_kaleidoscope")],
            ],
        ),
        "money_path": (
            "money",
            [
                [InlineKeyboardButton(text="🌟 Путь Души (1200 ✨)", callback_data="tg:svc:final")],
                [InlineKeyboardButton(text="👑 Новое Я VIP (2900 ✨)", callback_data="tg:spread:tarot_new_me")],
            ],
        ),
        "choice_yesno": (
            "choice",
            [
                [InlineKeyboardButton(text="🔮 Спроси у звезд (500 ✨)", callback_data="tg:oracle")],
                [InlineKeyboardButton(text="🃏 Анти-Таро (500 ✨)", callback_data="tg:antitaro")],
                [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
            ],
        ),
        "choice_fast": (
            "choice",
            [
                [InlineKeyboardButton(text="✨ Быстрый ответ (100 ✨)", callback_data="tg:micro_insight")],
                [InlineKeyboardButton(text="🔮 Спроси у звезд (500 ✨)", callback_data="tg:oracle")],
            ],
        ),
        "choice_dream": (
            "choice",
            [
                [InlineKeyboardButton(text="🌙 Сонник (1000 ✨)", callback_data="tg:dream")],
            ],
        ),
        "choice_oracles": (
            "choice",
            [
                [InlineKeyboardButton(text="📜 Славянский Чарослов (600 ✨)", callback_data="tg:charoslov")],
                [InlineKeyboardButton(text="🏺 Оракул Египта (700 ✨)", callback_data="tg:egyptian_oracle")],
                [InlineKeyboardButton(text="🌑 Теневой Оракул (700 ✨)", callback_data="tg:shadow_oracle")],
            ],
        ),
        "self_photo": (
            "self",
            [
                [InlineKeyboardButton(text="✋ Хиромантия по ладони (1200 ✨)", callback_data="tg:palmistry")],
                [InlineKeyboardButton(text="👁 Окуломантия по глазу (1200 ✨)", callback_data="tg:oculomancy")],
            ],
        ),
        "self_karma": (
            "self",
            [
                [InlineKeyboardButton(text="🌑 Теневая сторона (700 ✨)", callback_data="tg:svc:shadow")],
                [InlineKeyboardButton(text="🧭 Карма-Навигатор (900 ✨)", callback_data="tg:karma")],
                [InlineKeyboardButton(text="🐺 Тотем-Проводник (900 ✨)", callback_data="tg:totem")],
            ],
        ),
        "self_astro": (
            "self",
            [
                [InlineKeyboardButton(text="⚗️ Цифровой Алхимик (700 ✨)", callback_data="tg:alchemist")],
                [InlineKeyboardButton(text="🗺 Астро-Карты (900 ✨)", callback_data="tg:astro_geo")],
                [InlineKeyboardButton(text="✨ Сигил-Мастер (1000 ✨)", callback_data="tg:sigil")],
            ],
        ),
    }
    parent_topic, rows = branches.get(branch, branches["choice_fast"])
    rows = list(rows)
    rows.append(
        [
            InlineKeyboardButton(text="⬅️ Назад", callback_data=f"tg:situation:{parent_topic}"),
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
