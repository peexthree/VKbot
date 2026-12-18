import re
import random
import json
import asyncio
from loguru import logger
from vkbottle import Keyboard, KeyboardButtonColor, Callback
from vkbottle.bot import Message
from modules.bot_init import bot
from database import get_user, update_user, set_user_state
from cache import acquire_lock, release_lock, god_mode_is_allowed
from modules.utils import (
    ADMIN_ID,
    HIDDEN_CIPHER_WORDS,
    upload_local_photo,
    get_sections_keyboard,
    start_dynamic_typing,
    stop_dynamic_typing,
    ghost_edit,
)
from modules.profile.keyboards import get_syndicate_keyboard, get_cancel_seal_keyboard, get_profile_keyboard


async def show_balance_logic(
    vk_id: int,
    peer_id: int,
    message: Message = None,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    await set_user_state(vk_id, "")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        user = await get_user(vk_id)
        if not user:
            await ghost_edit(bot.api, peer_id, "ДАННЫЕ ОТСУТСТВУЮТ. Напишите 'Начать'.", conversation_message_id=conversation_message_id)
            return
        balance = int(user.get("balance", 0) or 0)
        text = (
            f"✨ ТВОЙ ТЕКУЩИЙ БАЛАНС: {balance} Энергии звезд\n\n"
            "Энергия звезд необходима для проведения глубоких ритуалов и получения ответов от матрицы.\n\n"
            "💡 СОВЕТ ПРОВОДНИКА:\n"
            "Приобретать энергию пакетами гораздо выгоднее. Пакеты по 10 000 и 50 000 ✨ дают максимальную силу по лучшей цене."
        )

        typing_msg_id = await stop_dynamic_typing(peer_id)

        from modules.keyboards import vertical_kb
        kb = vertical_kb([
            ("💳 ПОПОЛНИТЬ БАЛАНС", {"cmd": "tariff_page", "idx": 0}, KeyboardButtonColor.POSITIVE),
            ("👤 ПРОФИЛЬ", "profile_menu", KeyboardButtonColor.PRIMARY),
            ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY)
        ])

        att = await upload_local_photo(bot.api, "uslugi/tariffs.jpeg", peer_id=vk_id)

        await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id, message_id=typing_msg_id, keyboard=kb, attachment=att)
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def show_profile_logic(
    vk_id: int,
    peer_id: int,
    message: Message = None,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    """Премиум-профиль — точно такой вид, как ты показал"""
    await set_user_state(vk_id, "")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        user = await get_user(vk_id)
        if not user:
            text = "❌ Не удалось найти ваш профиль. Напишите 'Начать'"
            await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id)
            return

        # Фото текущего скина (маскот никогда не используется)
        active_skin = user.get("active_skin", "olesya")
        from modules.utils.consts import SKIN_VISUALS, SKIN_DISPLAY_NAMES
        skin_filename = "uslugi/" + SKIN_VISUALS.get(active_skin, "ol.jpeg")
        photo = await upload_local_photo(bot.api, skin_filename, peer_id=vk_id)

        # Определение отображаемого имени персонажа
        skin_display_name = SKIN_DISPLAY_NAMES.get(active_skin, active_skin)

        # Данные
        first_name = user.get("first_name") or "Адепт"
        if first_name == "Адепт":
            try:
                user_info = await bot.api.users.get(user_ids=[vk_id])
                if user_info:
                    first_name = user_info[0].first_name
            except Exception:
                pass

        # Получаем данные рождения из Redis с надежным фолбэком на Supabase/БД
        from cache import get_birth_data_or_fallback
        birth_data = await get_birth_data_or_fallback(vk_id, user=user) or {}

        b_date = birth_data.get("date", "⏳ Данные истекли")
        b_city = birth_data.get("city", "")

        birth_display = f"{b_date} — {b_city}" if b_city else b_date

        balance = int(user.get("balance", 0) or 0)
        visit_streak = user.get("visit_streak", 0)

        # Расчет уровня Адепта
        from modules.utils.logic import calculate_user_rank
        level, rank = calculate_user_rank(user)

        # Прогресс по реальным открытым картам
        # FIX (аудит 2026-11-10): NULL в БД давал len(None) -> TypeError
        unlocked_cards = user.get("unlocked_cards") or {}
        unlocked_count = len(unlocked_cards)
        progress = min(10, int((unlocked_count / 78) * 10))
        progress_bar = "█" * progress + "░" * (10 - progress)

        destiny_info = ""
        from cache import get_destiny_card_data
        destiny_data = await get_destiny_card_data(vk_id)
        if destiny_data:
            from cards_data import get_card_data
            c_data = get_card_data(destiny_data.get("card_id", "0"))
            destiny_info = f"⭐ МОЯ КАРТА СУДЬБЫ: {c_data.get('name', 'Неизвестно')}\n"

        # Динамическое приветствие от проводника
        greeting = "Я слежу за твоим прогрессом."
        if visit_streak > 5: greeting = "Твоя связь с матрицей впечатляет."
        if balance > 2000: greeting = "Твой энергетический потенциал огромен."
        if unlocked_count > 20: greeting = "Ты уже не просто гость, ты часть системы."

        # Извлекаем статистику
        purchased = user.get("purchased_sections", {})
        clicks = purchased.get("stats_clicks", 0)
        total_seconds = purchased.get("stats_total_seconds", 0)
        total_rubles = purchased.get("stats_total_rubles", 0)

        hours = int(total_seconds // 3600)
        minutes = int((total_seconds % 3600) // 60)
        time_str = f"{hours}ч {minutes}м" if hours > 0 else f"{minutes}м"

        # Определение статуса Шепота звезд
        expires_str = user.get("transit_sub_expires_at")
        whisper_status = "Не активна"
        if expires_str:
            import datetime as dt
            try:
                # В Supabase может быть ISO с Z или без. Преобразуем к TZ-aware UTC для сравнения.
                exp_date = dt.datetime.fromisoformat(expires_str.replace('Z', '+00:00'))
                now_utc = dt.datetime.now(dt.timezone.utc)
                if exp_date > now_utc:
                    whisper_status = f"до {exp_date.strftime('%d.%m.%Y')}"
            except Exception:
                pass

        email_status_str = ""
        email_status = user.get("verification_status")
        if email_status in ("linked", "merged") and user.get("email"):
            email_status_str = f"📧 Email: {user.get('email')}\n"

        profile_text = (
            "💳 ЛИЧНЫЙ ПРОФИЛЬ\n\n"
            f"👤 {first_name} | {rank}\n"
            f"💠 Уровень: {level} | 🔥 Стрик: {visit_streak} дней\n"
            f"📍 {birth_display}\n\n"
            f"{destiny_info}"
            f"{email_status_str}"
            f"💬 {greeting}\n\n"
            f"📊 ТВОЯ СТАТИСТИКА:\n"
            f"🛰 Шепот звезд: {whisper_status}\n"
            f"🔘 Нажатий: {clicks} | ⏳ В пути: {time_str}\n"
            f"💰 Внесено: {total_rubles} RUB\n\n"
            f"✨ БАЛАНС: {balance} Энергии звезд\n"
            f"🃏 ГРИМУАР: {unlocked_count}/78 [{progress_bar}]"
        )

        keyboard = get_profile_keyboard(user)

        # Stop typing and get message_id used if any
        typing_msg_id = await stop_dynamic_typing(peer_id)

        # Если у нас уже было сообщение от тайпинга или нам передали conv_id — редактируем
        await ghost_edit(
            bot.api,
            peer_id,
            profile_text,
            conversation_message_id=conversation_message_id,
            message_id=typing_msg_id,
            attachment=photo,
            keyboard=keyboard
        )
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def god_mode_logic(vk_id: int, message: Message, skip_lock: bool = False):
    await set_user_state(vk_id, "")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, message.peer_id)
        user = await get_user(vk_id)
        if not user:
            await message.answer("Сначала напиши 'Начать'")
            return
        # Пасхалка «лайн голос»: безлимит только для близких из списка магистра
        if vk_id != ADMIN_ID and not await god_mode_is_allowed(vk_id):
            await message.answer(
                "🐾 Лайн вздохнул во сне и уткнулся носом в лапы.\n\nГолос пса слышат немногие."
            )
            return
        new_balance = int(user.get("balance", 0) or 0) + 100000
        await update_user(vk_id, {"balance": new_balance})
        from database import add_event

        asyncio.create_task(add_event(vk_id, "god_mode_activated"))
        kb_json = await get_sections_keyboard(vk_id, user)
        await bot.api.messages.send(
            peer_id=message.peer_id,
            message="ЛАЙН ПОДАЛ ГОЛОС. ВАМ НАЧИСЛЕНО 100 000 ЭНЕРГИИ ЗВЕЗД.",
            keyboard=kb_json,
            random_id=random.getrandbits(63)
        )
    finally:
        await stop_dynamic_typing(message.peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def syndicate_dashboard_logic(
    vk_id: int,
    peer_id: int,
    message: Message = None,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    await set_user_state(vk_id, "")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        user = await get_user(vk_id)
        if not user:
            return
        purchased = user.get("purchased_sections", {})
        syndicate_count = purchased.get("syndicate_count", 0)
        syndicate_energy = purchased.get("syndicate_energy", 0)

        from modules.utils.logic import get_syndicate_rank
        rank = get_syndicate_rank(syndicate_count)

        if syndicate_count >= 10:
            progress_text = "Ты достиг абсолютного доминирования в своем кругу."
        elif syndicate_count >= 5:
            left = 10 - syndicate_count
            progress_text = f"До статуса Теневой Архитектор осталось {left} адепт(а)."
        elif syndicate_count >= 3:
            left = 5 - syndicate_count
            progress_text = f"До статуса Теневой Кардинал осталось {left} адепт(а)."
        elif syndicate_count >= 1:
            left = 3 - syndicate_count
            progress_text = f"До статуса Мастер Вербовки осталось {left} адепт(а)."
        else:
            progress_text = "До статуса Вербовщик остался 1 адепт."

        text = (
            "👥 МОЙ КРУГ 👥\n\n"
            f"Твой текущий ранг: {rank}\n"
            f"Призвано адептов: {syndicate_count}\n"
            f"Сгенерировано энергии: {syndicate_energy} ✨\n\n"
            f"{progress_text}\n\n"
            "Расширяй свой круг влияния. За каждого нового адепта ты получаешь 500 чистой Энергии звезд."
        )
        is_promo_used = purchased.get("promo_used", False)
        kb_json = get_syndicate_keyboard(is_promo_used)

        att = await upload_local_photo(bot.api, "uslugi/syndicate.jpeg", peer_id=vk_id)

        typing_msg_id = await stop_dynamic_typing(peer_id)
        await ghost_edit(
            bot.api,
            peer_id,
            text,
            conversation_message_id=conversation_message_id,
            message_id=typing_msg_id,
            keyboard=kb_json,
            attachment=att
        )
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def get_seal_logic(
    vk_id: int,
    peer_id: int,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    await set_user_state(vk_id, "")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        user = await get_user(vk_id)
        if not user: return

        purchased = user.get("purchased_sections", {})
        cipher = purchased.get("shadow_cipher")
        if not cipher:
            from modules.utils.logic import generate_shadow_cipher
            cipher = generate_shadow_cipher()
            purchased["shadow_cipher"] = cipher
            await update_user(vk_id, {"purchased_sections": purchased})

        # FIX (аудит 2026-11-10): хардкод group_id заменен на GROUP_ID из env
        # (при переносе сообщества ссылка-призыв осталась бы чужой)
        from modules.utils.consts import GROUP_ID
        group_id = GROUP_ID
        text = (
            "✨ ТВОЙ ТЕНЕВОЙ ШИФР ✨\n"
            "Используй его, чтобы призвать новых адептов в систему.\n\n"
            f"💠 ШИФР: {cipher}\n\n"
            "🔗 ССЫЛКА ДЛЯ ПРИЗЫВА (vk.me):\n"
            f"https://vk.me/club{group_id}?ref={cipher}\n\n"
            "------------------\n"
            "КАК ЭТО РАБОТАЕТ:\n"
            "1. Передай шифр или ссылку другу.\n"
            "2. Он активирует её при входе в систему.\n"
            "3. ТЫ получаешь +500 ✨ мгновенно.\n"
            "4. ОН получает +500 ✨ на старт.\n\n"
            "Призови 5 адептов, чтобы стать Теневым Кардиналом."
        )

        typing_msg_id = await stop_dynamic_typing(peer_id)
        kb = Keyboard(inline=True)
        kb.add(Callback("⬅️ МОЙ КРУГ", payload={"cmd": "profile_action", "action": "syndicate"}), color=KeyboardButtonColor.PRIMARY)
        kb.row()
        kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)

        att = await upload_local_photo(bot.api, "uslugi/Fluffy_holding_neon-pink_spark_202607122313.jpeg", peer_id=vk_id)

        await ghost_edit(
            bot.api,
            peer_id,
            text,
            conversation_message_id=conversation_message_id,
            message_id=typing_msg_id,
            keyboard=kb.get_json(),
            attachment=att
        )
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def enter_seal_logic(vk_id: int, message: Message, skip_lock: bool = False):
    await set_user_state(vk_id, "waiting_for_seal")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, message.peer_id)
        kb_json = get_cancel_seal_keyboard()
        att = await upload_local_photo(bot.api, "uslugi/Fluffy_watching_arcane_code_202607122311.jpeg", peer_id=vk_id)
        await bot.api.messages.send(
            peer_id=message.peer_id,
            message="Введи Теневой Шифр, который тебе передал другой адепт:",
            keyboard=kb_json,
            attachment=att,
            random_id=random.getrandbits(63)
        )
    finally:
        await stop_dynamic_typing(message.peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def cancel_seal_logic(vk_id: int, peer_id: int, message: Message, skip_lock: bool = False):
    await set_user_state(vk_id, "")
    await syndicate_dashboard_logic(vk_id, peer_id, message, skip_lock=skip_lock)


async def apply_promo_logic(vk_id: int, message: Message, skip_lock: bool = False, override_ref: str = None):
    await set_user_state(vk_id, "")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, message.peer_id)
        ref_text = override_ref.strip() if override_ref else message.text.strip()
        text = ref_text.upper()

        # 1. Проверка на Скрытый Сакральный Шифр (динамические коды)
        if re.match(rf"^({'|'.join(HIDDEN_CIPHER_WORDS)})-\d+$", text):
            from database import call_rpc
            from cache import invalidate_user_cache
            res = await call_rpc("activate_hidden_promo", {"p_user_id": vk_id, "p_code": text})
            if isinstance(res, dict) and res.get("status") == "success":
                # RPC начислил энергию мимо ORM - сбрасываем кэш профиля
                await invalidate_user_cache(vk_id)

            if not res or (isinstance(res, dict) and res.get("status") == "error"):
                error_code = res.get("code") if isinstance(res, dict) else "UNKNOWN"
                if error_code == "NOT_FOUND":
                    await message.answer("Матрица не узнает этот шифр. Проверь символы или поищи свежий ключ в последних постах группы.")
                elif error_code == "ALREADY_ACTIVATED":
                    await message.answer("Ты уже взламывал этот сектор матрицы и забрал свою награду. Дважды один баг не срабатывает. Ищи новый шифр в свежих постах.")
                elif error_code == "LIMIT_REACHED":
                    await message.answer("👹 Опоздал. Скрытый код полностью выжжен и уничтожен. 10 человек оказались быстрее, внимательнее и голоднее тебя. В следующий раз включай уведомления на посты и не спи, когда вселенная раздает ресурсы.")
                else:
                    await message.answer("Произошел сбой при дешифрации. Попробуй позже.")
                return

            # Успешная активация
            reward = res.get("reward", 0)
            current_uses = res.get("current_uses", 0)
            max_uses = res.get("max_uses", 10)

            # Стилизованный ответ
            await message.answer(
                f"🔮 Система зафиксировала ввод ключа дешифрации. Ты успешно активировал скрытый шифр и забираешь +{reward} энергии ⚡. "
                f"Ты был {current_uses}-м по счету (осталось {max_uses - current_uses} активаций). Матрица запомнила твой код."
            )
            return

        # 2. Проверка на автопостинг (ref=autopost_topic_name)
        if ref_text.lower().startswith("autopost_"):
            topic_name = ref_text[9:] # Отрезаем "autopost_"
            from database.autoposter import record_post_click
            await record_post_click(vk_id, topic_name)
            logger.info(f"Зафиксирован клик по автопосту: {topic_name} от пользователя {vk_id}")
            # После фиксации клика продолжаем обычный старт
            from modules.registration import start_handler
            return await start_handler(message, skip_lock=True)

        # 3. Реферальная система (Теневые Шифры)
        match_old = re.match(r"^(ПРОМО|ПЕЧАТЬ)-(\d+)$", text)
        cipher = None
        referrer = None

        if match_old:
            referrer_id = int(match_old.group(2))
            referrer = await get_user(referrer_id)
        else:
            # Пытаемся найти как теневой шифр (6 символов)
            cipher = text.replace("REF=", "") # На случай если передали с префиксом ссылки

            # Строгая валидация шифра: только латиница и цифры, длина 6-12 символов
            if not re.match(r"^[A-Z0-9]{6,12}$", cipher):
                if not override_ref:
                    await message.answer("Матрица не узнает этот шифр. Проверь символы или попроси актуальный код у друга.")
                return

            from database import get_user_by_cipher
            referrer = await get_user_by_cipher(cipher)

        user = await get_user(vk_id)
        is_new = False
        if not user:
            from database import create_user
            user = await create_user(vk_id=vk_id, first_name="")
            if not user:
                from modules.registration import STORAGE_UNAVAILABLE_TEXT, _storage_retry_keyboard
                await message.answer(
                    STORAGE_UNAVAILABLE_TEXT,
                    keyboard=_storage_retry_keyboard(),
                )
                return
            is_new = True

        purchased = user.get("purchased_sections", {})
        if purchased.get("promo_used"):
            if not override_ref: # Не спамим если это автоматический deep link
                await message.answer("Твоя матрица уже была усилена Шифром ранее. Путь открыт лишь однажды. Выстраивай свой личный круг, чтобы получить больше энергии.")
            return

        if not referrer:
            if not override_ref:
                await message.answer("Матрица не узнает этот шифр. Проверь символы или попроси актуальный код у друга.")
            return

        referrer_id = referrer.get("vk_id")
        if referrer_id == vk_id:
            if not override_ref:
                kb = Keyboard(inline=True)
                kb.add(Callback("👥 МОЙ КРУГ", payload={"cmd": "profile_action", "action": "syndicate"}), color=KeyboardButtonColor.PRIMARY)
                kb.row()
                kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)

                await message.answer(
                    "Ты не можешь использовать свой собственный Шифр. Матрица не терпит саморепликации.\n\n"
                    "Перешли свой шифр другу — когда он активирует его, вы оба получите по 500 Энергии звезд! ✨",
                    keyboard=kb.get_json()
                )
            return

        # Атомарное начисление (аудит 2026-12): RMW баланса из снимка затирал
        # параллельное пополнение через ЮKassa между get_user и update_user.
        from database import add_energy

        purchased["promo_used"] = True
        purchased["referrer_id"] = referrer_id
        await update_user(vk_id, {"purchased_sections": purchased})
        await add_energy(vk_id, 500)

        ref_purchased = referrer.get("purchased_sections", {})
        ref_purchased["syndicate_count"] = ref_purchased.get("syndicate_count", 0) + 1
        ref_purchased["syndicate_energy"] = ref_purchased.get("syndicate_energy", 0) + 500
        await update_user(referrer_id, {"purchased_sections": ref_purchased})
        await add_energy(referrer_id, 500)

        user_balance = int(user.get("balance", 0) or 0) + 500

        # Трекинг успешного использования шифра
        from database import add_event
        await add_event(vk_id, "referral_activated", {"referrer_id": referrer_id, "cipher": cipher or "old_style"})

        await message.answer(f"✨ ШИФР ПРИНЯТ! ✨\nТебе начислено 500 Энергии звезд за вступление в круг. Твой баланс: {user_balance} ✨")

        if is_new:
            from modules.registration import start_handler
            await start_handler(message, skip_lock=True)
        else:
            # Если пользователь уже был, но просто ввел код - возвращаем в меню
            from modules.registration import back_to_main_menu
            await back_to_main_menu(message)

        try:
            user_info = await bot.api.users.get(user_ids=[vk_id])
            first_name = user_info[0].first_name if user_info else "Адепт"

            push_msg = f"🌟 Твой круг растет! Пользователь {first_name} активировал твой Теневой Шифр. Зачислено 500 Энергии звезд."
            if ref_purchased.get("syndicate_count", 0) == 5:
                push_msg += "\n\nТвой ранг повышен до: Теневой Кардинал! Теперь тебе открыты скрытые возможности."

            await bot.api.messages.send(peer_id=referrer_id, message=push_msg, random_id=random.getrandbits(63))
        except Exception as e:
            logger.error(f"Push notification failed: {str(e)}")
    finally:
        await stop_dynamic_typing(message.peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def show_history_logic(
    vk_id: int,
    peer_id: int,
    page: int = 0,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    """Отображение истории разборов с пагинацией"""
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        user = await get_user(vk_id)
        if not user: return

        from cache import get_readings_history, get_destiny_card_data
        history = await get_readings_history(vk_id)

        # Специальный заголовок для Карты Судьбы (только на 0 странице)
        destiny_text = ""
        destiny_data = await get_destiny_card_data(vk_id)
        if page == 0 and destiny_data:
            from cards_data import get_card_data
            c_data = get_card_data(destiny_data.get("card_id", "0"))
            destiny_text = f"⭐ МОЯ КАРТА СУДЬБЫ: {c_data.get('name')}\n------------------\n\n"

        if not history and not destiny_data:
            text = "ТВОЙ СПИСОК ОТКРОВЕНИЙ ПОКА ПУСТ.\n\nЗакажи свой первый разбор в меню 'Услуги', чтобы он сохранился здесь."
        else:
            text = f"{destiny_text}📜 ТВОИ ПРОШЛЫЕ РАЗБОРЫ ({len(history)})\n\nЗдесь хранятся все твои обращения к системе."

        from modules.keyboards import get_history_inline_keyboard
        # Нужно передать в клавиатуру инфу о карте судьбы чтобы она была первой
        kb_json = get_history_inline_keyboard(history, destiny_data=destiny_data, page=page)

        att = await upload_local_photo(bot.api, "uslugi/history.jpeg", peer_id=vk_id)

        await ghost_edit(
            bot.api,
            peer_id,
            text,
            conversation_message_id=conversation_message_id,
            keyboard=kb_json,
            attachment=att
        )
    finally:
        if not skip_lock:
            await release_lock(vk_id)


async def show_history_item_logic(
    vk_id: int,
    peer_id: int,
    idx: int,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    """Отображение конкретного разбора из истории"""
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        user = await get_user(vk_id)
        if not user: return

        from cache import get_readings_history, get_destiny_card_data
        history = await get_readings_history(vk_id)
        if idx != -1 and (not history or idx >= len(history)):
            return

        # История хранится в прямом порядке, но отображаем мы последние сначала (через [::-1])
        # Чтобы правильно сопоставить индекс, нужно учесть это.
        # Однако проще передавать индекс в прямом списке.
        # В get_history_inline_keyboard я использую enumerate(history[-8:][::-1])
        # Это значит idx 0 соответствует последнему элементу и т.д.

        if idx == -1:
            destiny_data = await get_destiny_card_data(vk_id)
            if not destiny_data:
                # Пытаемся спарсить из ВК, чтобы предложить восстановить
                try:
                    users_info = await bot.api.users.get(user_ids=[vk_id], fields=["bdate", "city"])
                    bdate, city = "", ""
                    if users_info:
                        info = users_info[0]
                        bdate = info.bdate or ""
                        if info.city and hasattr(info.city, "title"): city = info.city.title

                    if bdate and city:
                        state_dict = {
                            "step": "confirm_data",
                            "date": bdate,
                            "time": "12:00",
                            "city": city,
                            "conv_id": conversation_message_id,
                            "original_intent": {"cmd": "view_history", "idx": -1}
                        }
                        await set_user_state(vk_id, json.dumps(state_dict))

                        kb = Keyboard(inline=True)
                        kb.add(Callback("✅ ВЕРНО", payload={"cmd": "confirm_registration"}), color=KeyboardButtonColor.POSITIVE)
                        kb.row().add(Callback("🔄 ИЗМЕНИТЬ", payload={"cmd": "edit_onboarding_data"}), color=KeyboardButtonColor.NEGATIVE)

                        text = (
                            "🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\n"
                            "Твой разбор Карты Судьбы был очищен. Чтобы восстановить его, пожалуйста, проверь верны ли твои данные:\n\n"
                            f"☾ Дата: {bdate}\n"
                            f"☾ Город: {city}\n"
                            "☾ Время: 12:00 (по умолчанию)\n\n"
                            "Всё верно?"
                        )
                        await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id, keyboard=kb.get_json())
                        return
                except Exception as e:
                    logger.error(f"Error parsing VK data for history destiny card: {e}")

                await bot.api.messages.send(peer_id=peer_id, message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nТвои данные были очищены. Чтобы снова увидеть Карту Судьбы, активируй её в разделе Услуг.", random_id=random.getrandbits(63))
                return
            item = {
                "title": "⭐ КАРТА СУДЬБЫ",
                "date": destiny_data.get("date"),
                "text": destiny_data.get("text")
            }
        else:
            # Индекс idx уже соответствует rev_history из get_history_inline_keyboard
            rev_history = history[::-1]
            if idx < 0 or idx >= len(rev_history):
                return
            item = rev_history[idx]
        text = f"📜 {item.get('title')} от {item.get('date')}\n\n{item.get('text')}"

        kb = Keyboard(inline=True)
        kb.add(Callback("⬅️ НАЗАД В СПИСОК", payload={"cmd": "history_menu"}), color=KeyboardButtonColor.PRIMARY)
        kb.row()
        kb.add(Callback("🏠 Главное меню", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)

        await ghost_edit(
            bot.api,
            peer_id,
            text,
            conversation_message_id=conversation_message_id,
            keyboard=kb.get_json()
        )
    finally:
        if not skip_lock:
            await release_lock(vk_id)


async def show_advanced_settings_logic(
    vk_id: int,
    peer_id: int,
    message: Message = None,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    """Отображение расширенных настроек и системы"""
    await set_user_state(vk_id, "")
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)

        user = await get_user(vk_id)
        purchased = user.get("purchased_sections", {}) if user else {}
        is_muted = purchased.get("whisper_muted", False)

        text = (
            "⚙️ СИСТЕМНЫЕ НАСТРОЙКИ\n\n"
            "Здесь ты можешь управлять своим аккаунтом и подписками."
        )

        from modules.profile.keyboards import get_advanced_settings_keyboard
        kb_json = get_advanced_settings_keyboard(vk_id, is_muted=is_muted)

        att = await upload_local_photo(bot.api, "uslugi/settings.jpeg", peer_id=vk_id)

        typing_msg_id = await stop_dynamic_typing(peer_id)
        await ghost_edit(
            bot.api,
            peer_id,
            text,
            conversation_message_id=conversation_message_id,
            message_id=typing_msg_id,
            keyboard=kb_json,
            attachment=att
        )
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def show_guide_logic(
    vk_id: int,
    peer_id: int,
    message: Message = None,
    skip_lock: bool = False,
    conversation_message_id: int = None
):
    """Главный экран Путеводителя"""
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        text = (
            "📖 ПУТЕВОДИТЕЛЬ ПО МАТРИЦЕ\n\n"
            "Приветствую тебя в сакральном хранилище знаний. Здесь собраны ключи к пониманию того, как устроено наше пространство. "
            "Это не просто бот — это мощный инструмент анализа твоей судьбы, объединяющий древнюю мудрость и современные алгоритмы.\n\n"
            "Выбери интересующий тебя раздел, чтобы раскрыть потенциал системы:"
        )

        typing_msg_id = await stop_dynamic_typing(peer_id)
        from modules.keyboards import get_guide_main_keyboard
        kb_json = get_guide_main_keyboard()

        att = await upload_local_photo(bot.api, "uslugi/guide.jpeg", peer_id=vk_id)

        await ghost_edit(
            bot.api,
            peer_id,
            text,
            conversation_message_id=conversation_message_id,
            message_id=typing_msg_id,
            keyboard=kb_json,
            attachment=att
        )
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def show_guide_energy_logic(vk_id: int, peer_id: int, conversation_message_id: int = None, skip_lock: bool = False):
    """Раздел Энергии в Путеводителе"""
    if not skip_lock and not await acquire_lock(vk_id): return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        text = (
            "✨ ЭНЕРГИЯ И ДАРЫ ЗВЕЗД\n\n"
            "Энергия — это эквивалент твоего внимания и намерения в нашей системе. Она необходима для проведения сложных вычислений и взаимодействия с AI-модулями.\n\n"
            "💎 ЦЕННОСТЬ:\n"
            "Курс фиксирован: 10 ✨ = 1 рубль.\n\n"
            "🔋 СПОСОБЫ ПОЛУЧЕНИЯ:\n"
            "• ПРИВЕТСТВЕННЫЙ ДАР: 50 ✨ ты получаешь сразу после синхронизации данных.\n"
            "• ЕЖЕДНЕВНЫЙ ЦИКЛ: Заходи в систему каждые 24 часа. Стрик посещений увеличивает твой бонус до 500 ✨ в день.\n"
            "• МОЙ КРУГ: Приглашай друзей. Каждый новый адепт приносит тебе 500 ✨, а ему дает мощный старт.\n"
            "• ПРЯМАЯ ПОДПИТКА: Ты всегда можешь пополнить баланс банковской картой, через СБП или VK Donut."
        )
        typing_msg_id = await stop_dynamic_typing(peer_id)
        from modules.keyboards import get_guide_sub_keyboard
        kb_json = get_guide_sub_keyboard("💳 ПОПОЛНИТЬ", {"cmd": "profile_action", "action": "tariffs"})

        att = await upload_local_photo(bot.api, "uslugi/tariffs.jpeg", peer_id=vk_id)
        await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id, message_id=typing_msg_id, keyboard=kb_json, attachment=att)
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def show_guide_services_logic(vk_id: int, peer_id: int, conversation_message_id: int = None, skip_lock: bool = False):
    """Раздел Услуг в Путеводителе"""
    if not skip_lock and not await acquire_lock(vk_id): return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        text = (
            "🔮 ГЛУБОКИЕ РАЗБОРЫ И СЕРВИСЫ\n\n"
            "Все практики разделены на тематические Кабинеты для точного поиска ответов:\n\n"
            "🔮 РАСКЛАДЫ ТАРО:\n"
            "• От экспресс-триад («Пауза или Конец», «Судьбоносная встреча», «Отношение партнера») до глубоких VIP-разборов на 20 арканов с личной PDF-книгой.\n\n"
            "👁 ПО ФОТО, ЛАДОНИ И АРТЕФАКТЫ:\n"
            "• Окуломантия (по фото радужки) и Хиромантия (по фото ладоней).\n"
            "• Сигил-Мастер (генерация личного знака желания) и Цифровой Алхимик.\n\n"
            "🧭 ПРОГНОЗ СУДЬБЫ И ОРАКУЛЫ:\n"
            "• Карма-Навигатор, Тотем-Проводник, Астро-Карты и Хроно-прогноз.\n"
            "• Оракул Египта, Теневой Оракул Лилит, Славянский Чарослов, Анти-Таро и Быстрый ответ на вопрос.\n\n"
            "❤️ ЛЮБОВЬ И СОВМЕСТИМОСТЬ:\n"
            "• Совместимость, Карта Судьбы, Сонник и 4 слоя матрицы (Сексуальность, Деньги, Тень, Путь)."
        )
        typing_msg_id = await stop_dynamic_typing(peer_id)
        from modules.keyboards import get_guide_sub_keyboard
        kb_json = get_guide_sub_keyboard("🛒 В КАТАЛОГ", {"cmd": "services_menu"})

        att = await upload_local_photo(bot.api, "uslugi/services.jpeg", peer_id=vk_id)
        await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id, message_id=typing_msg_id, keyboard=kb_json, attachment=att)
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def show_guide_syndicate_logic(vk_id: int, peer_id: int, conversation_message_id: int = None, skip_lock: bool = False):
    """Раздел Синдиката в Путеводителе"""
    if not skip_lock and not await acquire_lock(vk_id): return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        text = (
            "🤝 МОЙ КРУГ: СИЛА В ЕДИНСТВЕ\n\n"
            "Твое влияние в системе измеряется количеством адептов в твоем кругу. В профиле ты найдешь свой персональный 'Теневой Шифр'.\n\n"
            "📈 ПРИВИЛЕГИИ:\n"
            "1. ОБОЮДНЫЙ БОНУС: За каждого приглашенного ты и твой друг получаете по 500 ✨.\n"
            "2. ИЕРАРХИЯ: Призывай больше людей, чтобы повышать свой ранг в системе.\n"
            "3. РАНГИ:\n"
            "• Вербовщик (1 адепт)\n"
            "• Мастер Вербовки (3 адепта)\n"
            "• Теневой Кардинал (5 адептов)\n"
            "• Теневой Архитектор (10 адептов)\n\n"
            "Высшие ранги получают доступ к закрытым тестам и эксклюзивным Проводникам в Зале пророков."
        )
        typing_msg_id = await stop_dynamic_typing(peer_id)
        from modules.keyboards import get_guide_sub_keyboard
        kb_json = get_guide_sub_keyboard("🤝 В МОЙ КРУГ", {"cmd": "profile_action", "action": "syndicate"})

        att = await upload_local_photo(bot.api, "uslugi/syndicate.jpeg", peer_id=vk_id)
        await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id, message_id=typing_msg_id, keyboard=kb_json, attachment=att)
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)


async def show_guide_grimoire_logic(vk_id: int, peer_id: int, conversation_message_id: int = None, skip_lock: bool = False):
    """Раздел Гримуара в Путеводителе"""
    if not skip_lock and not await acquire_lock(vk_id): return
    try:
        await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)
        text = (
            "🃏 ГРИМУАР И ТВОЙ ПУТЬ\n\n"
            "Гримуар — это твоя личная коллекция открытых карт Таро. Каждая карта, полученная в ходе разборов, навсегда сохраняется здесь.\n\n"
            "🌌 СИСТЕМА РАНГОВ:\n"
            "Твой уровень (Level) растет за счет:\n"
            "• Получения новых разборов.\n"
            "• Открытия уникальных карт (всего их 78).\n"
            "• Регулярной активности в системе.\n\n"
            "🎖 ТВОЙ СТАТУС:\n"
            "От 'Неофита' до 'Магистра Матрицы'. Чем выше уровень, тем более 'умные' и глубокие ответы генерирует AI, подстраиваясь под твой накопленный опыт и энергетику."
        )
        typing_msg_id = await stop_dynamic_typing(peer_id)
        from modules.keyboards import get_guide_sub_keyboard
        kb_json = get_guide_sub_keyboard("📖 В ГРИМУАР", {"cmd": "profile_action", "action": "grimoire"})

        att = await upload_local_photo(bot.api, "uslugi/history.jpeg", peer_id=vk_id)
        await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id, message_id=typing_msg_id, keyboard=kb_json, attachment=att)
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)
