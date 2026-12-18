"""Базовые хендлеры Telegram-бота: /start, привязка VK-аккаунта, профиль и меню."""

import html
import re
from aiogram import F, Router
from loguru import logger
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from bots.tg.keyboards import (
    back_to_menu_kb,
    build_tma_url,
    catalog_hub_kb,
    community_hub_kb,
    main_menu_kb,
    situation_menu_kb,
    situation_result_kb,
    situation_sub_kb,
    wallet_hub_kb,
)
from bots.tg.profile_utils import (
    calculate_rank,
    get_lunar_phase_info,
    get_seasonal_line,
    get_skin_asset_rel,
    get_skin_display_name,
    get_skin_status_phrase,
    grimoire_progress_bar,
    redeem_promo_for_tg_user,
    touch_daily_streak,
)
from bots.tg.ui import ghost_edit, resolve_asset_path
from cache import (
    acquire_distributed_lock,
    consume_link_token,
    platform_key,
    release_distributed_lock,
    set_fsm_state,
)
from database import add_energy_by_account, create_tg_user, get_user_by_tg, link_tg_to_vk_account, update_tg_user

router = Router(name="start")


def _format_menu_text(user: dict, notice: str = "") -> str:
    name = html.escape(user.get("first_name") or "Путник")
    balance = int(user.get("balance") or 0)
    streak = int(user.get("visit_streak") or 0)
    level, rank = calculate_rank(user)
    skin = user.get("active_skin") or "olesya"
    status_phrase = html.escape(get_skin_status_phrase(skin))
    lunar_name, _ = get_lunar_phase_info()
    seasonal = get_seasonal_line()
    seasonal_block = f"\n{seasonal}" if seasonal else ""
    prefix = f"{notice}\n\n" if notice else ""
    return (
        f"{prefix}"
        f"🌙 <b>АНТИ-ТАР — Пространство Оракула</b>\n\n"
        f"👤 <b>{name}</b> · <i>{rank} (Ур. {level})</i>\n"
        f"⚡ Энергия: <b>{balance} ✨</b>  |  🔥 Стрик: <b>{streak} дн.</b>\n"
        f"{lunar_name}{seasonal_block}\n\n"
        f"💬 <i>«{status_phrase}»</i>\n\n"
        f"Выбери действие ниже:"
    )


async def _ensure_tg_user(tg_id: int, first_name: str = "", tg_username: str = "") -> dict | None:
    user = await get_user_by_tg(tg_id)
    if user:
        return user
    return await create_tg_user(tg_id, first_name=first_name, tg_username=tg_username)


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject) -> None:
    if not message.from_user or not message.bot:
        return

    tg_id = message.from_user.id
    first_name = message.from_user.first_name or ""
    tg_username = message.from_user.username or ""
    args = (command.args or "").strip()

    notice = ""
    if args.startswith("link_"):
        token = args.removeprefix("link_").strip()
        vk_id = await consume_link_token(token)
        if not vk_id:
            notice = "⚠️ Ссылка привязки устарела или уже использована. Запроси новую в VK-боте."
        else:
            lock_key = f"link:{vk_id}:{tg_id}"
            if await acquire_distributed_lock(lock_key, ttl=15):
                try:
                    res = await link_tg_to_vk_account(vk_id, tg_id, tg_username=tg_username)
                    status = res.get("status")
                    if status in ("linked", "already_linked"):
                        notice = "✨ <b>Аккаунт VK успешно привязан!</b> Баланс и прогресс объединены."
                    elif status == "vk_already_linked_other":
                        notice = "⚠️ Этот VK-аккаунт уже привязан к другому Telegram."
                    elif status == "tg_already_linked_other":
                        notice = "⚠️ Этот Telegram уже привязан к другому VK-аккаунту."
                    else:
                        notice = "⚠️ Звёзды сегодня туманны, не удалось завершить привязку. Попробуй позже."
                finally:
                    await release_distributed_lock(lock_key)
            else:
                notice = "⏳ Привязка уже выполняется, подожди пару секунд."

    existing_before = await get_user_by_tg(tg_id)
    user = await _ensure_tg_user(tg_id, first_name=first_name, tg_username=tg_username)
    if not user:
        await message.answer("Звёзды сегодня туманны, попробуй через минуту.")
        return

    if args.startswith("ref_") and existing_before is None:
        ref_raw = args.removeprefix("ref_").strip()
        if ref_raw.isdigit() and int(ref_raw) != tg_id:
            ref_lock = f"ref_init:{tg_id}"
            if await acquire_distributed_lock(ref_lock, ttl=15):
                try:
                    fresh_self = await get_user_by_tg(tg_id, strict=True) or user
                    purchased = dict(fresh_self.get("purchased_sections") or {})
                    if not purchased.get("referrer_id"):
                        ref_tg_id = int(ref_raw)
                        ref_user = await get_user_by_tg(ref_tg_id)
                        if ref_user and ref_user.get("account_id"):
                            await add_energy_by_account(str(ref_user["account_id"]), 150)
                            await update_tg_user(
                                ref_tg_id,
                                {"active_referrals_count": int(ref_user.get("active_referrals_count") or 0) + 1},
                            )
                            purchased["referrer_id"] = ref_tg_id
                            await update_tg_user(tg_id, {"purchased_sections": purchased})
                            if fresh_self.get("account_id"):
                                await add_energy_by_account(str(fresh_self["account_id"]), 50)
                                user = await get_user_by_tg(tg_id, strict=True) or fresh_self
                            notice = "🎁 <b>Ты пришёл по приглашению!</b> Тебе начислено +50 ✨ энергии."
                finally:
                    await release_distributed_lock(ref_lock)
        elif ref_raw:
            source_tag = re.sub(r"[^a-zA-Z0-9_-]", "", ref_raw)[:64]
            if source_tag:
                purchased = dict(user.get("purchased_sections") or {})
                purchased["utm_source"] = source_tag
                purchased["start_link"] = f"https://t.me/ANTITAR_BOT?start={args}"
                await update_tg_user(tg_id, {"purchased_sections": purchased})
                logger.info(f"TG start attribution: tg_id={tg_id} source={source_tag}")
    elif args and not args.startswith("link_"):
        purchased = dict(user.get("purchased_sections") or {})
        if not purchased.get("utm_source"):
            source_tag = re.sub(r"[^a-zA-Z0-9_-]", "", args)[:64]
            if source_tag:
                purchased["utm_source"] = source_tag
                purchased["start_link"] = f"https://t.me/ANTITAR_BOT?start={source_tag}"
                await update_tg_user(tg_id, {"purchased_sections": purchased})
                logger.info(f"TG start attribution: tg_id={tg_id} source={source_tag}")

    if args.startswith("promo_"):
        promo_raw = args.removeprefix("promo_").strip()
        promo_res = await redeem_promo_for_tg_user(tg_id, user, promo_raw)
        if promo_res.get("ok"):
            user = await get_user_by_tg(tg_id) or user
            notice = f"🎟 <b>Шифр активирован!</b> {promo_res['message']}"
        else:
            notice = f"⚠️ {promo_res['message']}"

    user = await touch_daily_streak(tg_id, user)

    # Мониторинг: алерт админу о новом пользователе (дедуп внутри notify_new_user)
    if existing_before is None:
        if args.startswith("ref_"):
            ref_val = re.sub(r"[^a-zA-Z0-9_-]", "", args.removeprefix("ref_").strip())[:28]
            source = f"ref:{ref_val}" if ref_val else "ref"
        elif args.startswith("link_"):
            source = "link_vk"
        elif args.startswith("promo_"):
            source = "promo"
        else:
            source = "direct"
        from bots.tg.monitoring import notify_new_user

        await notify_new_user(
            message.bot,
            tg_id,
            first_name=first_name,
            tg_username=tg_username,
            source=source,
        )

    if not user.get("is_registered") and not args.startswith("link_"):
        from bots.tg.handlers.onboarding import start_onboarding

        await start_onboarding(message.bot, message.chat.id, tg_id, first_name=first_name, notice=notice)
        return

    menu_media = (
        resolve_asset_path("uslugi/video/fluffy_loop.mp4")
        if (user.get("active_skin") == "fluffy" and resolve_asset_path("uslugi/video/fluffy_loop.mp4"))
        else resolve_asset_path("uslugi/main_menu.jpeg")
    )
    await ghost_edit(
        message.bot,
        message.chat.id,
        _format_menu_text(user, notice=notice),
        reply_markup=main_menu_kb(is_vk_linked=bool(user.get("vk_id"))),
        photo_path=menu_media,
    )


@router.message(Command("menu"))
async def cmd_menu(message: Message) -> None:
    if not message.from_user or not message.bot:
        return
    await set_fsm_state(platform_key("tg", message.from_user.id), "")
    user = await _ensure_tg_user(
        message.from_user.id,
        first_name=message.from_user.first_name or "",
        tg_username=message.from_user.username or "",
    )
    if not user:
        await message.answer("Звёзды сегодня туманны, попробуй через минуту.")
        return
    user = await touch_daily_streak(message.from_user.id, user)
    await ghost_edit(
        message.bot,
        message.chat.id,
        _format_menu_text(user),
        reply_markup=main_menu_kb(is_vk_linked=bool(user.get("vk_id"))),
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
    )


@router.callback_query(F.data == "tg:noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data == "tg:menu")
async def cb_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await set_fsm_state(platform_key("tg", callback.from_user.id), "")
    user = await _ensure_tg_user(
        callback.from_user.id,
        first_name=callback.from_user.first_name or "",
        tg_username=callback.from_user.username or "",
    )
    if not user:
        return
    user = await touch_daily_streak(callback.from_user.id, user)
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        _format_menu_text(user),
        reply_markup=main_menu_kb(is_vk_linked=bool(user.get("vk_id"))),
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:catalog")
async def cb_catalog(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await set_fsm_state(platform_key("tg", callback.from_user.id), "")
    text = (
        "🔮 <b>КАТАЛОГ И УСЛУГИ</b>\n\n"
        "Выбери направление:\n"
        "• <b>Расклады Таро</b> — ответы на вопросы о любви, будущем и выборе\n"
        "• <b>Прогноз судьбы и PDF</b> — глубокий анализ судьбы, кармы и совместимости\n"
        "• <b>По фото, ладони и снам</b> — Хиромантия по фото ладони, Сонник и Оракул"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=catalog_hub_kb(),
        photo_path=resolve_asset_path("uslugi/services.jpeg") or resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:situation_menu")
async def cb_situation_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await set_fsm_state(platform_key("tg", callback.from_user.id), "")
    text = (
        "🎯 <b>ПОДБОР ПО ВАШЕЙ СИТУАЦИИ</b>\n\n"
        "Выберите тему, которая сейчас волнует больше всего — покажу самые подходящие расклады и разборы:"
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=situation_menu_kb(),
        photo_path=resolve_asset_path("uslugi/services.jpeg") or resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:situation:"))
async def cb_situation_topic(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    topic = (callback.data or "").split(":")[-1]
    questions = {
        "love": "❤️ <b>ОТНОШЕНИЯ И ЛЮБОВЬ</b>\n\nУточните, что именно сейчас происходит?",
        "money": "💼 <b>РАБОТА, ДЕНЬГИ И ДЕЛА</b>\n\nЧто сейчас для вас важнее всего?",
        "choice": "🤔 <b>СЛОЖНЫЙ ВЫБОР И СОВЕТ</b>\n\nКакой формат ответа вам сейчас ближе?",
        "self": "✨ <b>ПОЗНАТЬ СЕБЯ И СУДЬБУ</b>\n\nЧерез что хотите заглянуть в себя?",
    }
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        questions.get(topic, questions["choice"]),
        reply_markup=situation_sub_kb(topic),
        photo_path=resolve_asset_path("uslugi/services.jpeg") or resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:sit_res:"))
async def cb_situation_result(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    branch = (callback.data or "").split(":")[-1]
    branch_texts = {
        "love_crisis": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>⚡ Пауза или Конец (400 ✨)</b> — быстрый расклад: есть ли шанс на возврат\n"
            "• <b>💔 Скучает ли партнер (700 ✨)</b> — глубокий взгляд на его/её эмоции сейчас"
        ),
        "love_feelings": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>👁 Отношение к Вам (500 ✨)</b> — мысли, чувства и скрытые намерения\n"
            "• <b>🔮 Наше Будущее (800 ✨)</b> — как будут развиваться отношения\n"
            "• <b>💖 Наши Отношения VIP (1900 ✨)</b> — полный разбор пары на 20 арканов + PDF"
        ),
        "love_search": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>💍 Судьбоносная встреча (400 ✨)</b> — когда и при каких обстоятельствах\n"
            "• <b>❤️ Моя Будущая Любовь (1000 ✨)</b> — портрет партнёра и путь к союзу"
        ),
        "love_passion": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>🔥 Сексуальность и Страсть (1000 ✨)</b> — разбор Венеры и Марса\n"
            "• <b>💖 Наши Отношения VIP (1900 ✨)</b> — полный VIP-разбор пары + PDF"
        ),
        "money_flow": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>💰 Денежный поток (900 ✨)</b> — точки финансового роста и карьеры\n"
            "• <b>✨ Быстрый ответ (100 ✨)</b> — короткий совет по текущей задаче"
        ),
        "money_forecast": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>⏳ Хроно-прогноз (700 ✨)</b> — удачные дни и пики активности на месяц\n"
            "• <b>❄️ Прогноз на сезон (800 ✨)</b> — ключевые события ближайших месяцев\n"
            "• <b>🎨 Калейдоскоп событий (1200 ✨)</b> — подробная карта перемен"
        ),
        "money_path": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>🌟 Путь Души (1200 ✨)</b> — предназначение и вектор реализации\n"
            "• <b>👑 Новое Я VIP (2900 ✨)</b> — масштабный разбор трансформации + PDF"
        ),
        "choice_yesno": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>🔮 Спроси у звезд (500 ✨)</b> — прямой ответ на ваш конкретный вопрос\n"
            "• <b>🃏 Анти-Таро (500 ✨)</b> — трезвый разбор ситуации без розовых очков\n"
            "• <b>✨ Быстрый ответ (100 ✨)</b> — экспресс-подсказка на ближайший час"
        ),
        "choice_fast": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>✨ Быстрый ответ (100 ✨)</b> — короткий совет на ближайший час\n"
            "• <b>🔮 Спроси у звезд (500 ✨)</b> — развёрнутый ответ Оракула"
        ),
        "choice_dream": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>🌙 Сонник (1000 ✨)</b> — глубокое толкование символов вашего сна"
        ),
        "choice_oracles": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>📜 Славянский Чарослов (600 ✨)</b> — обереги и ведовские советы\n"
            "• <b>🏺 Оракул Египта (700 ✨)</b> — три пророчества из Книги Тота\n"
            "• <b>🌑 Теневой Оракул (700 ✨)</b> — скрытые мотивы и ресурс"
        ),
        "self_photo": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>✋ Хиромантия (1200 ✨)</b> — разбор линий судьбы по фото ладони\n"
            "• <b>👁 Окуломантия (1200 ✨)</b> — портрет души по фото радужки глаза"
        ),
        "self_karma": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>🌑 Теневая сторона (700 ✨)</b> — скрытые страхи и точка силы\n"
            "• <b>🧭 Карма-Навигатор (900 ✨)</b> — кармические уроки и ключи\n"
            "• <b>🐺 Тотем-Проводник (900 ✨)</b> — ваше животное силы и совет"
        ),
        "self_astro": (
            "🎯 <b>ПОДОБРАНО ДЛЯ ВАС:</b>\n\n"
            "• <b>⚗️ Цифровой Алхимик (700 ✨)</b> — формула личного баланса\n"
            "• <b>🗺 Астро-Карты (900 ✨)</b> — лучшие города и места силы для вас\n"
            "• <b>✨ Сигил-Мастер (1000 ✨)</b> — личный графический талисман желания"
        ),
    }
    text = branch_texts.get(branch, branch_texts["choice_fast"])
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=situation_result_kb(branch),
        photo_path=resolve_asset_path("uslugi/services.jpeg") or resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:wallet")
async def cb_wallet(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await set_fsm_state(platform_key("tg", callback.from_user.id), "")
    user = await get_user_by_tg(callback.from_user.id)
    balance = int((user or {}).get("balance") or 0)
    text = (
        "💎 <b>ЭНЕРГИЯ И VIP</b>\n\n"
        f"⚡ Твой баланс: <b>{balance} ✨</b>\n\n"
        "Пополняй энергию звёзд, открывай VIP-статус, забирай ежедневный бонус или активируй промокод."
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=wallet_hub_kb(),
        photo_path=resolve_asset_path("uslugi/tariffs.jpeg") or resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:community")
async def cb_community(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    await set_fsm_state(platform_key("tg", callback.from_user.id), "")
    text = (
        "🤝 <b>КРУГ И ПОМОЩЬ</b>\n\n"
        "Присоединяйся к нашему каналу с тайными шифрами, приглашай друзей в свой круг за бонусную энергию "
        "или загляни в Гид и Поддержку."
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=community_hub_kb(),
        photo_path=resolve_asset_path("uslugi/syndicate.jpeg") or resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:profile")
async def cb_profile(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return
    user = await get_user_by_tg(callback.from_user.id)
    if not user:
        user = await _ensure_tg_user(
            callback.from_user.id,
            first_name=callback.from_user.first_name or "",
            tg_username=callback.from_user.username or "",
        )
    if not user:
        return

    name = html.escape(user.get("first_name") or "Путник")
    birth = html.escape(user.get("birth_date") or "не указана")
    city = html.escape(user.get("birth_city") or "")
    birth_line = f"{birth} ({city})" if city else birth
    skin_key = str(user.get("active_skin") or "olesya")
    skin = html.escape(get_skin_display_name(skin_key))
    profile_photo = resolve_asset_path(get_skin_asset_rel(skin_key)) or resolve_asset_path("uslugi/settings.jpeg")
    balance = int(user.get("balance") or 0)
    streak = int(user.get("visit_streak") or 0)
    level, rank = calculate_rank(user)
    unlocked = user.get("unlocked_cards") or {}
    unlocked_cnt = len(unlocked) if isinstance(unlocked, (dict, list)) else 0
    bar = grimoire_progress_bar(unlocked_cnt)
    whisper = "🔔 Включён" if user.get("is_subscribed", True) else "🔕 Отключён"
    vk_line = f"ID {user['vk_id']}" if user.get("vk_id") else "не привязан"

    destiny_line = ""
    destiny_data = user.get("destiny_card_data") or {}
    if isinstance(destiny_data, dict) and destiny_data.get("card_name"):
        destiny_line = f"⭐ Карта Судьбы: <b>{html.escape(str(destiny_data['card_name']))}</b>\n"

    text = (
        f"✨ <b>ЛИЧНЫЙ ПРОФИЛЬ</b>\n\n"
        f"👤 <b>{name}</b> | <i>{rank}</i>\n"
        f"💠 Уровень: <b>{level}</b> | 🔥 Стрик: <b>{streak} дн.</b>\n"
        f"📍 Рождение: <b>{birth_line}</b>\n"
        f"{destiny_line}"
        f"🔮 Проводник: <b>{skin}</b>\n"
        f"🛰 Шёпот звёзд: <b>{whisper}</b>\n"
        f"🔗 VK: <b>{vk_line}</b>\n\n"
        f"⚡ Баланс: <b>{balance} ✨</b>\n"
        f"🃏 Гримуар: <b>{unlocked_cnt}/78</b> <code>[{bar}]</code>"
    )
    profile_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🎭 Наставники", web_app=WebAppInfo(url=build_tma_url("guides"))),
                InlineKeyboardButton(text="⚙️ Настройки", callback_data="tg:settings"),
            ],
            [
                InlineKeyboardButton(text="📜 Мой шифр", callback_data="tg:my_seal"),
                InlineKeyboardButton(text="📖 Гид", callback_data="tg:guide"),
            ],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=profile_kb,
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data == "tg:link_info")
async def cb_link_info(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.message or not callback.bot:
        return
    text = (
        "🔗 <b>Привязка аккаунта VK</b>\n\n"
        "Чтобы объединить баланс, скины и коллекцию карт с ботом ВКонтакте:\n"
        "1. Открой бота АНТИ-ТАР во ВКонтакте.\n"
        "2. Нажми «Привязать Telegram» в профиле.\n"
        "3. Перейди по полученной ссылке сюда и нажми <b>Start</b>."
    )
    profile_kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🎭 Наставники", web_app=WebAppInfo(url=build_tma_url("guides"))),
                InlineKeyboardButton(text="⚙️ Настройки", callback_data="tg:settings"),
            ],
            [
                InlineKeyboardButton(text="📜 Мой шифр", callback_data="tg:my_seal"),
                InlineKeyboardButton(text="📖 Гид", callback_data="tg:guide"),
            ],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=profile_kb,
        photo_path=resolve_asset_path("uslugi/main_menu.jpeg"),
        message_id=callback.message.message_id,
    )
