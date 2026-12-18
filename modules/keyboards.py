import os
from vkbottle import Callback, Keyboard, KeyboardButtonColor, Text, OpenLink

ADMIN_ID = int(os.environ.get("ADMIN_ID", "27260796"))

def vertical_kb(buttons: list[tuple[str, str | dict, str]], nav_buttons: list[tuple[str, str | dict, str]] = None) -> str:
    """Хелпер для создания клавиатуры с защитой от превышения лимита 6 рядов VK API"""
    kb = Keyboard(inline=True)
    nav_rows = 1 if nav_buttons else 0
    max_btn_rows = 6 - nav_rows

    # Если кнопок больше доступных рядов, компактно пакуем по 2 кнопки в ряд
    step = 2 if len(buttons) > max_btn_rows else 1
    for i in range(0, len(buttons), step):
        chunk = buttons[i:i + step]
        for btn in chunk:
            label, payload, color = btn
            if isinstance(payload, str):
                payload = {"cmd": payload}
            kb.add(Callback(label, payload=payload), color=color)
        if i + step < len(buttons) or nav_buttons:
            kb.row()

    if nav_buttons:
        for btn in nav_buttons:
            label, payload, color = btn
            if isinstance(payload, str):
                payload = {"cmd": payload}
            kb.add(Callback(label, payload=payload), color=color)

    return kb.get_json()

def get_main_reply_keyboard(vk_id: int) -> str:
    """Нижняя статическая клавиатура (reply)"""
    kb = Keyboard(one_time=False, inline=False)
    kb.add(Text("🏠 ГЛАВНОЕ МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.PRIMARY)
    if vk_id == ADMIN_ID:
        kb.add(Text("⚙️ КОНСОЛЬ", payload={"cmd": "admin_console"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

def main_menu_kb(vk_id: int, user: dict | None = None) -> str:
    """ГЛАВНОЕ МЕНЮ - единственное место с горизонтальной строкой"""
    kb = Keyboard(inline=True)

    # Ряд 1
    from datetime import datetime, timezone
    cd_label = "🃏 Карта дня"
    cd_color = KeyboardButtonColor.POSITIVE
    if user:
        purchased = user.get("purchased_sections", {})
        last_used_str = purchased.get("card_of_day_last_used")
        if last_used_str:
            def _parse_iso(s):
                from datetime import datetime as dt
                return dt.fromisoformat(s.replace('Z', '+00:00'))

            last_time = _parse_iso(last_used_str)
            now = datetime.now(timezone.utc)
            diff = now - last_time
            if diff.total_seconds() < 24 * 3600:
                cd_color = KeyboardButtonColor.SECONDARY
                remaining = 24 * 3600 - int(diff.total_seconds())
                hours = remaining // 3600
                minutes = (remaining % 3600) // 60
                cd_label = f"⌛ {hours:02d}:{minutes:02d}"

    kb.add(Callback(cd_label, payload={"cmd": "card_of_day_menu"}), color=cd_color)
    kb.row()

    # Ряд 2
    kb.add(Callback("🔮 Услуги", payload={"cmd": "services_menu"}), color=KeyboardButtonColor.POSITIVE)
    kb.row()

    # Ряд 3 (Горизонтальный)
    kb.add(Callback("📖 Мои расклады", payload={"cmd": "profile_action", "action": "grimoire"}), color=KeyboardButtonColor.PRIMARY)
    kb.add(Callback("👥 Мой круг", payload={"cmd": "profile_action", "action": "syndicate"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()

    # Ряд 4
    kb.add(Callback("🎭 Наставники", payload={"cmd": "hall_of_prophets"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()

    # Ряд 5
    kb.add(Callback("❓ Как пользоваться", payload={"cmd": "guide"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()

    # Ряд 6 (Последний)
    kb.add(Callback("👤 Профиль", payload={"cmd": "profile_menu"}), color=KeyboardButtonColor.SECONDARY)

    return kb.get_json()

def services_menu_kb() -> str:
    """Единый корневой каталог услуг по категориям (Кабинеты) - строго до 6 рядов VK API"""
    kb = Keyboard(inline=True)
    # Ряд 1: Подбор по жизненной ситуации (каталог-навигатор)
    kb.add(Callback("🎯 Подобрать по моей ситуации", payload={"cmd": "situation_menu"}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    # Ряд 2: Расклады Таро + Быстрый ответ
    kb.add(Callback("🔮 Расклады Таро", payload={"cmd": "secret_arts_cat", "cat": "tarot_spreads"}), color=KeyboardButtonColor.POSITIVE)
    kb.add(Callback("✨ Быстрый ответ (100 ✨)", payload={"cmd": "secret_arts_item", "key": "micro_insight"}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    # Ряд 3: Биометрия и Артефакты
    kb.add(Callback("👁 По фото и ладони", payload={"cmd": "secret_arts_cat", "cat": "biometrics"}), color=KeyboardButtonColor.PRIMARY)
    kb.add(Callback("🎨 Артефакты", payload={"cmd": "secret_arts_cat", "cat": "artifacts"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    # Ряд 4: Проекции Судьбы и Древние Оракулы
    kb.add(Callback("🧭 Прогноз судьбы", payload={"cmd": "secret_arts_cat", "cat": "destiny"}), color=KeyboardButtonColor.PRIMARY)
    kb.add(Callback("🏺 Советы оракулов", payload={"cmd": "secret_arts_cat", "cat": "oracles"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    # Ряд 5: Энергия и Слияние
    kb.add(Callback("❤️ Любовь и совместимость", payload={"cmd": "secret_arts_cat", "cat": "energy_sync"}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    # Ряд 6: Навигация
    kb.add(Callback("⭐ Тарифы", payload={"cmd": "tariff_page", "idx": 0}), color=KeyboardButtonColor.SECONDARY)
    kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

def secret_arts_menu_kb() -> str:
    """Устаревшее имя, ведет на единое меню услуг"""
    return services_menu_kb()


def situation_menu_kb() -> str:
    """Навигатор подбора услуг по жизненной ситуации"""
    buttons = [
        ("❤️ Отношения и любовь", {"cmd": "situation_cat", "topic": "love"}, KeyboardButtonColor.POSITIVE),
        ("💼 Работа, деньги и дела", {"cmd": "situation_cat", "topic": "money"}, KeyboardButtonColor.PRIMARY),
        ("🤔 Сложный выбор и совет", {"cmd": "situation_cat", "topic": "choice"}, KeyboardButtonColor.PRIMARY),
        ("✨ Познать себя и судьбу", {"cmd": "situation_cat", "topic": "self"}, KeyboardButtonColor.PRIMARY),
    ]
    return vertical_kb(buttons, nav_buttons=[
        ("⬅️ В КАТАЛОГ", "services_menu", KeyboardButtonColor.SECONDARY),
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY),
    ])


def situation_sub_kb(topic: str) -> str:
    """Шаг 2 дерева: уточняющий вопрос по выбранной теме"""
    sub_questions = {
        "love": [
            ("⚡ Пауза, ссора или расставание", {"cmd": "situation_res", "branch": "love_crisis"}, KeyboardButtonColor.PRIMARY),
            ("👀 Его/её чувства, мысли и планы", {"cmd": "situation_res", "branch": "love_feelings"}, KeyboardButtonColor.PRIMARY),
            ("💍 Поиск любви / будущая встреча", {"cmd": "situation_res", "branch": "love_search"}, KeyboardButtonColor.PRIMARY),
            ("🔥 Страсть, близость, совместимость", {"cmd": "situation_res", "branch": "love_passion"}, KeyboardButtonColor.PRIMARY),
        ],
        "money": [
            ("💰 Деньги и финансовый рост", {"cmd": "situation_res", "branch": "money_flow"}, KeyboardButtonColor.PRIMARY),
            ("📅 Что ждёт в ближайшее время", {"cmd": "situation_res", "branch": "money_forecast"}, KeyboardButtonColor.PRIMARY),
            ("🌟 Предназначение и перемены", {"cmd": "situation_res", "branch": "money_path"}, KeyboardButtonColor.PRIMARY),
        ],
        "choice": [
            ("⚡ Нужен быстрый ответ сейчас", {"cmd": "situation_res", "branch": "choice_fast"}, KeyboardButtonColor.POSITIVE),
            ("🌙 Приснился необычный сон", {"cmd": "situation_res", "branch": "choice_dream"}, KeyboardButtonColor.PRIMARY),
            ("🏺 Глубокий знак от оракулов", {"cmd": "situation_res", "branch": "choice_oracles"}, KeyboardButtonColor.PRIMARY),
        ],
        "self": [
            ("✋ Разбор по фото ладони или глаз", {"cmd": "situation_res", "branch": "self_photo"}, KeyboardButtonColor.POSITIVE),
            ("🧭 Карма, характер, скрытые грани", {"cmd": "situation_res", "branch": "self_karma"}, KeyboardButtonColor.PRIMARY),
            ("🗺 Астрология и личный талисман", {"cmd": "situation_res", "branch": "self_astro"}, KeyboardButtonColor.PRIMARY),
        ],
    }
    buttons = sub_questions.get(topic, sub_questions["choice"])
    return vertical_kb(buttons, nav_buttons=[
        ("⬅️ НАЗАД К ТЕМАМ", "situation_menu", KeyboardButtonColor.SECONDARY),
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY),
    ])


def situation_result_kb(branch: str) -> str:
    """Шаг 3 дерева: 1-3 точные услуги под ответ пользователя"""
    branches = {
        "love_crisis": (
            "love",
            [
                ("⚡ Пауза или Конец (400 ✨)", {"cmd": "secret_arts_item", "key": "tarot_pause_end"}, KeyboardButtonColor.POSITIVE),
                ("💔 Скучает ли партнер (700 ✨)", {"cmd": "secret_arts_item", "key": "tarot_misses"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "love_feelings": (
            "love",
            [
                ("👁 Отношение к Вам (500 ✨)", {"cmd": "secret_arts_item", "key": "tarot_attitude"}, KeyboardButtonColor.POSITIVE),
                ("🔮 Наше Будущее (800 ✨)", {"cmd": "secret_arts_item", "key": "tarot_future"}, KeyboardButtonColor.PRIMARY),
                ("💖 Наши Отношения VIP (1900 ✨)", {"cmd": "secret_arts_item", "key": "tarot_relationship"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "love_search": (
            "love",
            [
                ("💍 Судьбоносная встреча (400 ✨)", {"cmd": "secret_arts_item", "key": "tarot_fiance"}, KeyboardButtonColor.POSITIVE),
                ("❤️ Будущая Любовь (1000 ✨)", {"cmd": "secret_arts_item", "key": "tarot_future_love"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "love_passion": (
            "love",
            [
                ("🔥 Страсть и притяжение (1000 ✨)", {"cmd": "secret_arts_item", "key": "sex"}, KeyboardButtonColor.POSITIVE),
                ("💖 Наши Отношения VIP (1900 ✨)", {"cmd": "secret_arts_item", "key": "tarot_relationship"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "money_flow": (
            "money",
            [
                ("💰 Денежный поток (900 ✨)", {"cmd": "secret_arts_item", "key": "money"}, KeyboardButtonColor.POSITIVE),
                ("✨ Быстрый ответ (100 ✨)", {"cmd": "secret_arts_item", "key": "micro_insight"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "money_forecast": (
            "money",
            [
                ("❄️ Прогноз на сезон (800 ✨)", {"cmd": "secret_arts_item", "key": "tarot_winter"}, KeyboardButtonColor.POSITIVE),
                ("🎨 Калейдоскоп событий (1200 ✨)", {"cmd": "secret_arts_item", "key": "tarot_kaleidoscope"}, KeyboardButtonColor.PRIMARY),
                ("⏳ Хроно-прогноз", {"cmd": "secret_arts_item", "key": "chrono"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "money_path": (
            "money",
            [
                ("🌟 Путь Души (1200 ✨)", {"cmd": "secret_arts_item", "key": "final"}, KeyboardButtonColor.POSITIVE),
                ("👑 Новое Я VIP (2900 ✨)", {"cmd": "secret_arts_item", "key": "tarot_new_me"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "choice_fast": (
            "choice",
            [
                ("✨ Быстрый ответ (100 ✨)", {"cmd": "secret_arts_item", "key": "micro_insight"}, KeyboardButtonColor.POSITIVE),
                ("🔮 Спроси у звезд (500 ✨)", {"cmd": "secret_arts_item", "key": "oracle"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "choice_dream": (
            "choice",
            [
                ("🌙 Сонник (разбор сна)", {"cmd": "secret_arts_item", "key": "dream"}, KeyboardButtonColor.POSITIVE),
            ],
        ),
        "choice_oracles": (
            "choice",
            [
                ("🃏 Анти-Таро (500 ✨)", {"cmd": "secret_arts_item", "key": "antitaro"}, KeyboardButtonColor.POSITIVE),
                ("🏺 Оракул Египта", {"cmd": "secret_arts_item", "key": "egyptian_oracle"}, KeyboardButtonColor.PRIMARY),
                ("🌑 Теневой Оракул", {"cmd": "secret_arts_item", "key": "shadow_oracle"}, KeyboardButtonColor.PRIMARY),
                ("📜 Славянский Чарослов", {"cmd": "secret_arts_item", "key": "charoslov"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "self_photo": (
            "self",
            [
                ("✋ Хиромантия (по ладони)", {"cmd": "secret_arts_item", "key": "palmistry"}, KeyboardButtonColor.POSITIVE),
                ("👁 Окуломантия (по глазу)", {"cmd": "secret_arts_item", "key": "oculomancy"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "self_karma": (
            "self",
            [
                ("🌑 Теневая сторона (700 ✨)", {"cmd": "secret_arts_item", "key": "shadow"}, KeyboardButtonColor.POSITIVE),
                ("🧭 Карма-Навигатор", {"cmd": "secret_arts_item", "key": "karma"}, KeyboardButtonColor.PRIMARY),
                ("🐺 Тотем-Проводник", {"cmd": "secret_arts_item", "key": "totem"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
        "self_astro": (
            "self",
            [
                ("🗺 Астро-Карты", {"cmd": "secret_arts_item", "key": "astro_geo"}, KeyboardButtonColor.POSITIVE),
                ("✨ Сигил-Мастер (талисман)", {"cmd": "secret_arts_item", "key": "sigil"}, KeyboardButtonColor.PRIMARY),
                ("⚗️ Цифровой Алхимик", {"cmd": "secret_arts_item", "key": "alchemist"}, KeyboardButtonColor.PRIMARY),
            ],
        ),
    }
    parent_topic, buttons = branches.get(branch, branches["choice_fast"])
    return vertical_kb(buttons, nav_buttons=[
        ("⬅️ НАЗАД", {"cmd": "situation_cat", "topic": parent_topic}, KeyboardButtonColor.SECONDARY),
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY),
    ])

def category_menu_kb(category_key: str, user_purchased: dict = None, vip_unlimited: bool = False) -> str:
    """Меню конкретного кабинета (категории услуг)"""
    buttons = []
    if category_key == "tarot_spreads":
        from configs.tarot_spreads import TAROT_SPREADS
        for sp_key, sp in TAROT_SPREADS.items():
            buttons.append((sp["menu_title"], {"cmd": "secret_arts_item", "key": sp_key}, KeyboardButtonColor.PRIMARY))
    elif category_key == "biometrics":
        buttons.append(("👁 Окуломантия (1200 ✨)", {"cmd": "secret_arts_item", "key": "oculomancy"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("✋ Хиромантия (1200 ✨)", {"cmd": "secret_arts_item", "key": "palmistry"}, KeyboardButtonColor.PRIMARY))
    elif category_key == "artifacts":
        buttons.append(("🎨 Сигил-Мастер (1000 ✨)", {"cmd": "secret_arts_item", "key": "sigil"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🧪 Алхимик Кода (700 ✨)", {"cmd": "secret_arts_item", "key": "alchemist"}, KeyboardButtonColor.PRIMARY))
    elif category_key == "destiny":
        buttons.append(("🧬 Карма-Навигатор (900 ✨)", {"cmd": "secret_arts_item", "key": "karma"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🐾 Тотем-Проводник (900 ✨)", {"cmd": "secret_arts_item", "key": "totem"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🗺 Астро-Карты (900 ✨)", {"cmd": "secret_arts_item", "key": "astro_geo"}, KeyboardButtonColor.PRIMARY))
    elif category_key == "oracles":
        buttons.append(("🏺 Оракул Египта (700 ✨)", {"cmd": "secret_arts_item", "key": "egyptian_oracle"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("👤 Теневой Оракул (700 ✨)", {"cmd": "secret_arts_item", "key": "shadow_oracle"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("⏱ Хроно-Прогноз (700 ✨)", {"cmd": "secret_arts_item", "key": "chrono"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🌾 Чарослов Дня (600 ✨)", {"cmd": "secret_arts_item", "key": "charoslov"}, KeyboardButtonColor.PRIMARY))
    elif category_key == "energy_sync":
        buttons.append(("❤️ Совместимость (1500 ✨)", {"cmd": "secret_arts_item", "key": "synastry"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("⭐ Карта Судьбы (1500 ✨)", {"cmd": "secret_arts_item", "key": "destiny_card"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🌙 Сонник (1000 ✨)", {"cmd": "secret_arts_item", "key": "dream"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🔥 Сексуальность (1000 ✨)", {"cmd": "secret_arts_item", "key": "sex"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("💰 Денежный поток (900 ✨)", {"cmd": "secret_arts_item", "key": "money"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("👹 Ваши демоны (700 ✨)", {"cmd": "secret_arts_item", "key": "shadow"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🧭 Ваш путь в жизни (1200 ✨)", {"cmd": "secret_arts_item", "key": "final"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🔮 Спроси у звезд (500 ✨)", {"cmd": "secret_arts_item", "key": "oracle"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("🃏 Анти-Таро (500 ✨)", {"cmd": "secret_arts_item", "key": "antitaro"}, KeyboardButtonColor.PRIMARY))
        buttons.append(("✨ Быстрый ответ (100 ✨)", {"cmd": "secret_arts_item", "key": "micro_insight"}, KeyboardButtonColor.PRIMARY))

    return vertical_kb(buttons, nav_buttons=[
        ("⬅️ НАЗАД В КАТАЛОГ", "services_menu", KeyboardButtonColor.SECONDARY)
    ])

def totem_quiz_step1_kb() -> str:
    """Тотем шаг 1: Время суток"""
    return vertical_kb([
        ("🌅 Рассвет", {"cmd": "totem_quiz_s1", "val": "🌅 Рассвет"}, KeyboardButtonColor.PRIMARY),
        ("☀️ Полдень", {"cmd": "totem_quiz_s1", "val": "☀️ Полдень"}, KeyboardButtonColor.PRIMARY),
        ("🌇 Закат", {"cmd": "totem_quiz_s1", "val": "🌇 Закат"}, KeyboardButtonColor.PRIMARY),
        ("🌌 Полночь", {"cmd": "totem_quiz_s1", "val": "🌌 Полночь"}, KeyboardButtonColor.PRIMARY),
    ], nav_buttons=[
        ("❌ ОТМЕНА", "secret_arts_menu", KeyboardButtonColor.NEGATIVE)
    ])

def totem_quiz_step2_kb() -> str:
    """Тотем шаг 2: Стихия"""
    return vertical_kb([
        ("🔥 Пламя", {"cmd": "totem_quiz_s2", "val": "🔥 Пламя"}, KeyboardButtonColor.PRIMARY),
        ("💧 Вода", {"cmd": "totem_quiz_s2", "val": "💧 Вода"}, KeyboardButtonColor.PRIMARY),
        ("🌪 Воздух", {"cmd": "totem_quiz_s2", "val": "🌪 Воздух"}, KeyboardButtonColor.PRIMARY),
        ("🪵 Земля", {"cmd": "totem_quiz_s2", "val": "🪵 Земля"}, KeyboardButtonColor.PRIMARY),
    ], nav_buttons=[
        ("❌ ОТМЕНА", "secret_arts_menu", KeyboardButtonColor.NEGATIVE)
    ])

def karma_quiz_step1_kb() -> str:
    """Карма шаг 1: Символ"""
    return vertical_kb([
        ("✵ Руна", {"cmd": "karma_quiz_s1", "val": "✵ Руна"}, KeyboardButtonColor.PRIMARY),
        ("✥ Врата", {"cmd": "karma_quiz_s1", "val": "✥ Врата"}, KeyboardButtonColor.PRIMARY),
        ("❖ Кристалл", {"cmd": "karma_quiz_s1", "val": "❖ Кристалл"}, KeyboardButtonColor.PRIMARY),
        ("❂ Спираль", {"cmd": "karma_quiz_s1", "val": "❂ Спираль"}, KeyboardButtonColor.PRIMARY),
    ], nav_buttons=[
        ("❌ ОТМЕНА", "secret_arts_menu", KeyboardButtonColor.NEGATIVE)
    ])

def karma_quiz_step2_kb() -> str:
    """Карма шаг 2: Цвет ауры"""
    return vertical_kb([
        ("🟣 Фиолетовый", {"cmd": "karma_quiz_s2", "val": "🟣 Фиолетовый"}, KeyboardButtonColor.PRIMARY),
        ("🟢 Изумрудный", {"cmd": "karma_quiz_s2", "val": "🟢 Изумрудный"}, KeyboardButtonColor.PRIMARY),
        ("🔴 Алый", {"cmd": "karma_quiz_s2", "val": "🔴 Алый"}, KeyboardButtonColor.PRIMARY),
        ("🟡 Золотой", {"cmd": "karma_quiz_s2", "val": "🟡 Золотой"}, KeyboardButtonColor.PRIMARY),
    ], nav_buttons=[
        ("❌ ОТМЕНА", "secret_arts_menu", KeyboardButtonColor.NEGATIVE)
    ])

def profile_menu_kb(user: dict | None = None) -> str:
    """Меню Профиля"""
    buttons = [
        ("✨ Баланс энергии", "balance", KeyboardButtonColor.PRIMARY),
        ("🎭 Наставники", {"cmd": "profile_action", "action": "change_skin"}, KeyboardButtonColor.PRIMARY),
    ]
    status = user.get("verification_status") if user else None
    if status not in ("linked", "merged"):
        buttons.append(("📧 Привязать Email", {"cmd": "profile_action", "action": "bind_email"}, KeyboardButtonColor.PRIMARY))
    # QA 2026-12: без TG_BOT_USERNAME в env кнопка ведёт в текстовую заглушку -
    # не рисуем её, пока не задан username бота
    if not (user and user.get("tg_id")) and os.getenv("TG_BOT_USERNAME", "").strip():
        buttons.append(("📱 Привязать Telegram", {"cmd": "profile_action", "action": "bind_telegram"}, KeyboardButtonColor.PRIMARY))
    buttons.append(("⚙️ Настройки", {"cmd": "profile_action", "action": "settings"}, KeyboardButtonColor.SECONDARY))
    return vertical_kb(buttons, nav_buttons=[
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY)
    ])

def settings_menu_kb(vk_id: int, is_muted: bool = False) -> str:
    """Меню Настроек"""
    sub_label = "🔔 Включить Шепот" if is_muted else "🔕 Отключить Шепот"
    sub_action = "resume_sub" if is_muted else "cancel_sub"

    buttons = [
        ("📝 Изменить данные", {"cmd": "profile_action", "action": "change_data"}, KeyboardButtonColor.PRIMARY),
        ("🔄 Сбросить аккаунт", {"cmd": "profile_action", "action": "reset_account"}, KeyboardButtonColor.SECONDARY),
        (sub_label, {"cmd": "profile_action", "action": sub_action}, KeyboardButtonColor.SECONDARY),
        ("📞 Поддержка", "support", KeyboardButtonColor.PRIMARY),
        # QA 2026-12: экран «Система» раньше был достижим только текстовой
        # командой «⚙️ система» - добавляем явную кнопку входа
        ("⚙️ Система", {"cmd": "profile_action", "action": "advanced_settings"}, KeyboardButtonColor.SECONDARY),
    ]

    nav_buttons = []
    if vk_id == ADMIN_ID:
        nav_buttons.append(("🛠️ КОНСОЛЬ", "admin_console", KeyboardButtonColor.SECONDARY))

    nav_buttons.append(("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY))
    return vertical_kb(buttons, nav_buttons=nav_buttons)

def after_pdf_kb(section: str, card: str = None) -> str:
    """Клавиатура после генерации PDF"""
    kb = Keyboard(inline=True)
    kb.add(Callback("📜 ПОЛНЫЙ PDF-ОТЧЕТ", payload={"cmd": "gen_pdf", "section": section, "card": card}), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    # Ачивка Джека Воробья: засчитываем по факту клика на коллбэк и показываем ссылку
    kb.add(Callback("📤 Поделиться в VK", payload={"cmd": "share_click", "section": section, "card": card}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Callback("⭐️ Оценить прогноз", payload={"cmd": "show_rating", "section": section, "card": card}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

def rating_keyboard(section: str, card: str = None) -> str:
    """Клавиатура выбора оценки (1-5)"""
    kb = Keyboard(inline=True)
    for i in range(1, 6):
        kb.add(Callback(str(i), payload={"cmd": "set_rating", "val": i, "section": section, "card": card}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Callback("⬅️ Назад", payload={"cmd": "back_to_forecast", "section": section, "card": card}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

def feedback_skip_keyboard() -> str:
    """Клавиатура с кнопкой Пропустить для комментария"""
    kb = Keyboard(inline=True)
    kb.add(Callback("Пропустить", payload={"cmd": "skip_feedback"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

def post_pdf_kb(section: str, card: str = None) -> str:
    """Клавиатура ПОСЛЕ того как PDF уже получен"""
    kb = Keyboard(inline=True)
    kb.add(Callback("📤 Поделиться в VK", payload={"cmd": "share_click", "section": section, "card": card}), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

def confirmation_kb(action_payload: dict, cost: int) -> str:
    """Клавиатура подтверждения покупки"""
    kb = Keyboard(inline=True)
    kb.add(Callback(f"✅ ДА, КУПИТЬ ({cost} ✨)", payload=action_payload), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Callback("❌ ОТМЕНА", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()

# --- Остальные клавиатуры (совместимость) ---

def get_history_inline_keyboard(history: list, destiny_data: dict = None, page: int = 0) -> str:
    """Клавиатура истории разборов с пагинацией"""
    kb = Keyboard(inline=True)

    ITEMS_PER_PAGE = 3
    # История отображается в обратном порядке (новые сверху)
    rev_history = history[::-1]
    total_items = len(rev_history)
    total_pages = (total_items + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE if total_items > 0 else 1
    page = page % total_pages

    # Сначала Карта Судьбы (только на первой странице)
    if page == 0 and destiny_data:
        from cards_data import get_card_data
        c_data = get_card_data(destiny_data.get("card_id", "0"))
        kb.add(Callback(f"⭐ КАРТА СУДЬБЫ: {c_data.get('name')}", payload={"cmd": "view_history", "idx": -1}), color=KeyboardButtonColor.POSITIVE)
        kb.row()

    start_idx = page * ITEMS_PER_PAGE
    end_idx = start_idx + ITEMS_PER_PAGE
    current_items = rev_history[start_idx:end_idx]

    for i, item in enumerate(current_items):
        real_idx = start_idx + i
        label = f"📜 {item.get('title', 'Разбор')} ({item.get('date', '')})"
        kb.add(Callback(label[:40], payload={"cmd": "view_history", "idx": real_idx}), color=KeyboardButtonColor.PRIMARY)
        kb.row()

    if total_pages > 1:
        kb.add(Callback("◀️", payload={"cmd": "history_menu", "page": page - 1}), color=KeyboardButtonColor.SECONDARY)
        kb.add(Callback(f"{page + 1}/{total_pages}", payload={"cmd": "history_menu", "page": page}), color=KeyboardButtonColor.SECONDARY)
        kb.add(Callback("▶️", payload={"cmd": "history_menu", "page": page + 1}), color=KeyboardButtonColor.SECONDARY)
        kb.row()

    kb.add(Callback("⬅️ Назад в архив", payload={"cmd": "profile_action", "action": "grimoire"}), color=KeyboardButtonColor.PRIMARY)
    return kb.get_json()

def get_catalog_inline_keyboard(idx: int, total_items: int, item_type: str, button_label: str, button_cmd: str, item_key: str, filter_val: str = None, user: dict = None) -> str:
    kb = Keyboard(inline=True)

    # Кнопка действия (Купить/Получить) - Сначала подтверждение
    # Но для Бесплатной карты дня и пополнений подтверждение не нужно.
    if item_key == "destiny_card" and user:
        purchased = user.get("purchased_sections", {})
        if purchased.get("destiny_card_purchased"):
            kb.add(Callback("👀 ПОСМОТРЕТЬ", payload={"cmd": "destiny_card_info"}), color=KeyboardButtonColor.POSITIVE)
            kb.row()
            kb.add(Callback("🔄 ОБНОВИТЬ (1000 ✨)", payload={"cmd": "confirm_buy", "type": "service", "key": "destiny_card_update"}), color=KeyboardButtonColor.PRIMARY)
        else:
            kb.add(Callback("⭐ КУПИТЬ (1500 ✨)", payload={"cmd": "confirm_buy", "type": "service", "key": "destiny_card"}), color=KeyboardButtonColor.POSITIVE)
    elif item_key == "card_of_day" or button_cmd == "card_of_day" or item_key.startswith("topup_"):
        actual_label = button_label
        actual_color = KeyboardButtonColor.POSITIVE
        if item_key == "card_of_day" and user:
            from datetime import datetime as dt, timezone
            purchased = user.get("purchased_sections", {})
            last_used_str = purchased.get("card_of_day_last_used")
            if last_used_str:
                last_time = dt.fromisoformat(last_used_str.replace('Z', '+00:00'))
                now = dt.now(timezone.utc)
                diff = now - last_time
                if diff.total_seconds() < 24 * 3600:
                    actual_color = KeyboardButtonColor.SECONDARY
                    remaining = 24 * 3600 - int(diff.total_seconds())
                    hours = remaining // 3600
                    minutes = (remaining % 3600) // 60
                    actual_label = f"⌛ {hours:02d}:{minutes:02d}"
        kb.add(Callback(actual_label, payload={"cmd": button_cmd, "type": item_type, "key": item_key}), color=actual_color)
    elif user and item_key in ["palmistry", "dream"]:
        # Каталог «Тайные искусства» требует списания энергии со всех пользователей
        kb.add(Callback(button_label, payload={"cmd": "confirm_buy", "type": item_type, "key": item_key}), color=KeyboardButtonColor.POSITIVE)
    else:
        # Для остальных - ведем на экран подтверждения
        kb.add(Callback(button_label, payload={"cmd": "confirm_buy", "type": item_type, "key": item_key}), color=KeyboardButtonColor.POSITIVE)
    kb.row()

    if item_type == "tariff":
        kb.add(OpenLink(link="https://vk.com/@taroanti-oferta", label="📜 ОФЕРТА"))
        kb.row()

    if total_items > 1:
        prev_payload = {"cmd": f"{item_type}_page", "idx": idx - 1}
        next_payload = {"cmd": f"{item_type}_page", "idx": idx + 1}
        if filter_val:
            prev_payload["filter"] = filter_val
            next_payload["filter"] = filter_val

        kb.add(Callback("⬅️ НАЗАД", payload=prev_payload), color=KeyboardButtonColor.SECONDARY)
        kb.add(Callback("ВПЕРЕД ➡️", payload=next_payload), color=KeyboardButtonColor.SECONDARY)
        kb.row()

    # Избегаем дублирования рядов
    if item_type == "service" and filter_val:
        kb.add(Callback("⬅️ В КАТАЛОГ", payload={"cmd": "services_menu"}), color=KeyboardButtonColor.SECONDARY)
        kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)
    else:
        kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()

# Заглушки для старых функций (для плавной миграции)
async def get_main_inline_keyboard(vk_id: int, user: dict | None) -> str:
    return main_menu_kb(vk_id, user)

def get_profile_inline_keyboard(user: dict | None = None) -> str:
    return profile_menu_kb(user)

def get_settings_inline_keyboard(vk_id: int = 0, is_muted: bool = False) -> str:
    return settings_menu_kb(vk_id, is_muted=is_muted)

def get_syndicate_inline_keyboard(is_promo_used: bool) -> str:
    # Оставляем старую логику для синдиката, но причесываем
    return vertical_kb([
        ("📜 МОЙ ШИФР", {"cmd": "profile_action", "action": "get_seal"}, KeyboardButtonColor.PRIMARY),
        *([("✒️ ВВЕСТИ ШИФР", {"cmd": "profile_action", "action": "enter_seal"}, KeyboardButtonColor.SECONDARY)] if not is_promo_used else []),
    ], nav_buttons=[
        ("👤 В ПРОФИЛЬ", "profile_menu", KeyboardButtonColor.PRIMARY),
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY)
    ])

# FIX (аудит 2026-11-10): удалена зомби-клавиатура get_skin_inline_keyboard -
# нигде не вызывалась, а её confirm_buy с key=skin_name вёл в тупик
# (prices.get(skin_name) = None -> молчаливый выход)

def get_guide_main_keyboard() -> str:
    return vertical_kb([
        ("✨ ЭНЕРГИЯ И ДАРЫ", "guide_energy", KeyboardButtonColor.PRIMARY),
        ("🔮 ГЛУБОКИЕ РАЗБОРЫ", "guide_services", KeyboardButtonColor.PRIMARY),
        ("🤝 МОЙ КРУГ", "guide_syndicate", KeyboardButtonColor.PRIMARY),
        ("🃏 ГРИМУАР И РАНГИ", "guide_grimoire", KeyboardButtonColor.PRIMARY),
    ], nav_buttons=[
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY)
    ])

def get_guide_sub_keyboard(action_label: str, action_payload: dict) -> str:
    return vertical_kb([
        (action_label, action_payload, KeyboardButtonColor.POSITIVE),
    ], nav_buttons=[
        ("⬅️ НАЗАД", "guide", KeyboardButtonColor.PRIMARY),
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY)
    ])

def get_advanced_settings_inline_keyboard(vk_id: int, is_muted: bool = False) -> str:
    """Меню системных настроек"""
    sub_label = "🔔 Включить Шепот" if is_muted else "🔕 Отключить Шепот"
    sub_action = "resume_sub" if is_muted else "cancel_sub"

    buttons = [
        ("🔄 Сбросить аккаунт", {"cmd": "profile_action", "action": "reset_account"}, KeyboardButtonColor.SECONDARY),
        (sub_label, {"cmd": "profile_action", "action": sub_action}, KeyboardButtonColor.SECONDARY),
    ]
    return vertical_kb(buttons, nav_buttons=[
        ("👤 В ПРОФИЛЬ", "profile_menu", KeyboardButtonColor.PRIMARY),
        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY)
    ])

def get_sections_keyboard(vk_id: int, user: dict) -> str:
    """Старый хелпер, возвращает главное меню"""
    return main_menu_kb(vk_id, user)
