import asyncio
import datetime
import json
import math
import os
import random
import tempfile
from loguru import logger
from cache import redis_client
from vkbottle import Callback, GroupEventType, Keyboard, KeyboardButtonColor, OpenLink
from vkbottle.bot import BotLabeler


async def safe_edit(
    peer_id,
    message,
    conversation_message_id=None,
    keyboard=None,
    attachment=None,
    **kwargs,
):
    """Обертка для безопасного редактирования с защитой от Flood Control."""
    # Используем ghost_edit для унификации логики и защиты от Flood Control
    await ghost_edit(
        bot.api,
        peer_id=peer_id,
        message=message,
        conversation_message_id=conversation_message_id,
        keyboard=keyboard,
        attachment=attachment,
        **kwargs,
    )


from cache import (
    acquire_lock,
    check_throttle,
    release_lock,
    set_fsm_state,
)
from cards_data import get_card_data
from database import get_user, set_user_state, update_user, save_feedback
from modules.bot_init import bot
from modules.keyboards import rating_keyboard, feedback_skip_keyboard
from modules.utils import (
    SKIN_ASSETS,
    generate_premium_pdf,
    get_fsm_step,
    ghost_edit,
    pdf_semaphore,
    upload_local_photo,
    upload_pdf_to_vk,
    delete_bot_message,
)
from modules.utils.visual import generate_shadow_mirror_card
from modules.utils.consts import MYSTIC_STATUS_PHRASES
from modules.admin import process_admin_cmd, show_admin_console
from modules.profile import (
    settings_handler,
    settings_choose_character,
    show_grimoire_page,
    view_card_direct,
    show_grimoire_main,
)
from modules.profile.settings import process_skin_action_logic
from modules.profile.views import (
    show_guide_logic,
    show_guide_energy_logic,
    show_guide_services_logic,
    show_guide_syndicate_logic,
    show_guide_grimoire_logic,
    syndicate_dashboard_logic,
)
from modules.services import show_services, show_tariffs
from modules.tarot import card_of_day_logic, process_oracle_final
from configs.tarot_spreads import TAROT_SPREADS, TAROT_SPREAD_KEYS, TAROT_SPREAD_PRICES

from .logic import process_payment_and_generate, execute_generation

labeler = BotLabeler()


@labeler.raw_event(GroupEventType.MESSAGE_EVENT, dataclass=dict)
async def message_event_handler(event: dict):
    try:
        await _message_event_handler_wrapped(event)
    except (ConnectionResetError, asyncio.TimeoutError) as e:
        logger.warning(f"Network error in message_event_handler: {e}")
    except Exception as e:
        logger.exception(f"Unhandled error in message_event_handler: {e}")


async def _message_event_handler_wrapped(event: dict, skip_lock: bool = False):
    obj = event.get("object", {})
    vk_id = obj.get("user_id")
    peer_id = obj.get("peer_id")
    event_id = obj.get("event_id")
    payload = obj.get("payload", {})
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except Exception:
            logger.error(f"Failed to parse payload: {payload}")

    if not isinstance(payload, dict):
        payload = {}

    # --- ФИКС ТАЙМАУТА: Отвечаем мгновенно до тяжелых операций ---
    user_data = None
    if event_id and vk_id and not skip_lock:
        from cache import check_and_mark_event_seen

        # Мгновенный in-memory дедуп: исключает повторный ответ на один event_id без сетевых задержек
        if not check_and_mark_event_seen(f"event_answered:{event_id}", ttl=30.0):
            logger.debug(f"Event {event_id} already answered or being processed")
            return

        # Спринт P1-3: тот же дедуп в Redis фоновой таской (не задерживаем
        # мгновенный ответ VK) - переживает рестарт процесса между ретраями
        async def _mark_redis_dedup():
            try:
                from cache import redis_client as _dedup_rc
                await _dedup_rc.set(f"seen:event_answered:{event_id}", "1", ex=30, nx=True)
            except Exception:
                pass

        asyncio.create_task(_mark_redis_dedup())

        cmd = payload.get("cmd")
        action = payload.get("action")

        # 1. МГНОВЕННЫЙ ОТВЕТ VK API ДЛЯ СНЯТИЯ СПИННЕРА (<50мс)
        # Определяем текст снэкбара исключительно из payload в оперативной памяти (0 запросов к БД).
        # ВАЖНО: всегда передаем event_data (show_snackbar), иначе VK Web client оставляет кнопку
        # в состоянии вечной загрузки и блокирует обновление DOM до следующего стороннего клика!
        nav_msg = None
        if "spread_card" in payload or "oracle_card" in payload or cmd == "global_draw":
            nav_msg = "✦ Аркан выбран... 🎴"
        elif cmd in ["global_cut", "spread_cut", "oracle_cut"]:
            nav_msg = "✦ Колода снята... ✨"
        elif cmd == "skin_quest":
            nav_msg = "Квест Проводника открыт... 🎭"
        elif cmd in ["buy", "buy_skin"]:
            nav_msg = "✦ Настраиваю связь со звездами..."
        elif cmd == "confirm_buy":
            nav_msg = "✦ Подтверждаю заказ... ✨"
        elif cmd == "share_click":
            nav_msg = "Карточка для пересылки готова!"
        elif cmd == "main_menu":
            nav_msg = "Синхронизация с центром матрицы... ✨"
        elif cmd in ["services_menu", "service_page", "secret_arts_menu"]:
            nav_msg = "Вскрываю витрину глубоких откровений... 🔮"
        elif cmd in ["secret_arts_cat", "secret_arts_item"]:
            nav_msg = "Открываю раздел таинств... 🔮"
        elif action == "grimoire" or cmd in ["grimoire_page", "grimoire_cards_list"]:
            nav_msg = "Доступ к Гримуару карт получен... 🃏"
        elif cmd in ["history_menu", "view_history"]:
            nav_msg = "Дешифровка хроники откровений... 📜"
        elif cmd in ["balance", "tariff_page"]:
            nav_msg = "Считывание энергетического потенциала... ✨"
        elif action == "change_skin" or cmd in ["hall_of_prophets", "skin_page", "skins_page"]:
            nav_msg = "Вход в Зал Проводников разблокирован... 🎭"
        elif cmd in ["profile_menu", "profile_action"]:
            nav_msg = "Синхронизация с личным профилем... 👤"
        elif cmd in ["settings_menu", "settings_action"]:
            nav_msg = "Священные настройки... ⚙️"
        elif cmd in ["guide", "guide_page"]:
            nav_msg = "Открываю Путеводитель... 🧭"
        elif cmd in ["destiny_card_info", "view_card"]:
            nav_msg = "Изучаю карту судьбы... 🧭"
        elif cmd in ["get_referral", "syndicate"]:
            nav_msg = "Священный круг... 👥"
        elif cmd in ["show_rating", "set_rating", "rate_reading"]:
            nav_msg = "Оценка принята... ⭐"
        elif cmd in ["card_of_day_menu", "card_of_day"]:
            nav_msg = "Считываю карту дня... 🃏"
        else:
            nav_msg = "✦ Открываю... ✨"

        try:
            await bot.api.messages.send_message_event_answer(
                event_id=event_id,
                user_id=vk_id,
                peer_id=peer_id,
                event_data=json.dumps(
                    {"type": "show_snackbar", "text": nav_msg},
                    ensure_ascii=False,
                ),
            )
        except Exception as e:
            err_msg = str(e).lower()
            if "invalid event_id" in err_msg or "event_id" in err_msg:
                logger.debug(f"Event {event_id} already acknowledged or expired in VK: {e}")
            else:
                logger.warning(f"Could not answer event {event_id}: {e}")

        # 2. Проверка регистрации для предотвращения обхода онбординга
        user_data = await get_user(vk_id)
        is_registered = user_data.get("is_registered") if user_data else False
        if user_data and is_registered is None:
            # Обратная совместимость для старых записей и мок-тестов
            is_registered = True

        if not is_registered or cmd == "start":
            allowed_onboarding_cmds = [
                "quick_start_card",
                "choose_onboarding_skin",
                "confirm_registration",
                "edit_onboarding_data",
                "skip_birth_time",
                "skin_page",
                "skins_page",
                "skin_quest",
                "set_skin",
                "buy_skin",
            ]
            if cmd not in allowed_onboarding_cmds:
                from modules.registration import start_handler
                class DummyMessage:
                    def __init__(self, from_id, peer_id, conversation_message_id):
                        self.from_id = from_id
                        self.peer_id = peer_id
                        self.conversation_message_id = conversation_message_id
                        self.text = "начать"
                        self.attachments = []
                        self.fwd_messages = []
                        self.reply_message = None
                        self.payload = None
                        self.ref = None

                    async def answer(self, message, **kwargs):
                        return await safe_edit(
                            peer_id=self.peer_id,
                            message=message,
                            conversation_message_id=self.conversation_message_id,
                            **kwargs,
                        )

                dummy_msg = DummyMessage(vk_id, peer_id, obj.get("conversation_message_id"))
                await start_handler(dummy_msg)
                return

        # Специальная обработка для share_click
        if cmd == "share_click":
            from modules.skins import unlock_skin

            await unlock_skin(bot.api, vk_id, "jack_sparrow")

            card_id = payload.get("card")
            user = user_data or await get_user(vk_id)

            card_name = "Тайный Аркан"
            thesis_snippet = "Твой путь начертан звездами."

            if user:
                if card_id:
                    c_data = get_card_data(card_id)
                    card_name = c_data.get("name", card_name)

                import re
                from cache import get_latest_reading

                latest_reading = await get_latest_reading(vk_id)
                latest_text = ""
                if latest_reading:
                    latest_text = latest_reading.get("text", "")

                if latest_text:
                    # Очистка от технических заголовков
                    clean_text = re.sub(
                        r"^(ХИРОМАНТИЯ|СОННИК|КАРТА ДНЯ|СЕКСУАЛЬНОСТЬ|БОГАТСТВО|ТЕНЬ|ПУТЬ|СИНАСТРИЯ|ОРАКУЛ|АНТИТАРО|РАЗБОР)\s+",
                        "",
                        latest_text,
                        flags=re.IGNORECASE,
                    ).strip()
                    # Берем первое предложение
                    sentences = re.split(r"[.!?]", clean_text)
                    if sentences:
                        thesis_snippet = sentences[0].strip()

            # Формируем виральное сообщение
            ref_link = (
                f"https://vk.me/club219181948?ref=result_{card_id}"
                if card_id
                else "https://vk.me/club219181948?ref=result"
            )
            viral_text = f"Смотри, какой Аркан выпал мне в Анти-Таро: {card_name}. {thesis_snippet}\n\nПопробуй и ты: {ref_link}"

            # Загружаем картинку (карту или брендинг)
            photo_file = (
                f"{card_id}.jpeg"
                if card_id and os.path.exists(os.path.join("cards", f"{card_id}.jpeg"))
                else "uslugi/main_menu.jpeg"
            )
            attachment = await upload_local_photo(bot.api, photo_file, peer_id=vk_id)

            # Отправляем карточку для шаринга
            await bot.api.messages.send(
                peer_id=peer_id,
                message=viral_text,
                attachment=attachment,
                random_id=random.getrandbits(63),
            )

            # Отправляем инструкцию отдельным сообщением
            await bot.api.messages.send(
                peer_id=peer_id,
                message="👆 Просто перешли это сообщение своим друзьям!",
                random_id=random.getrandbits(63),
            )
    elif event_id:
        logger.warning(
            f"Event {event_id} received without vk_id, cannot remove spinner"
        )

    if not vk_id:
        return

    FAST_NAV_CMDS = {
        "profile_action",
        "main_menu",
        "services_menu",
        "secret_arts_menu",
        "profile_menu",
        "service_page",
        "tariff_page",
        "secret_arts_cat",
        "situation_menu",
        "situation_cat",
        "situation_res",
        "secret_arts_item",
        "spread_cut",
        "oracle_cut",
        "global_cut",
        "spread_card",
        "oracle_card",
        "global_draw",
        "grimoire_page",
        "grimoire_cards_list",
        "history_menu",
        "view_history",
        "show_rating",
        "set_rating",
        "rate_reading",
        "settings_menu",
        "choose_character",
        "skin_page",
        "skins_page",
        "feedback_skip",
        "skip_feedback",
        "card_of_day_menu",
        "destiny_card_info",
        "guide",
        "view_card",
        "get_referral",
        "back_to_forecast",
        "check_shadow_repost",
        "quick_start_card",
        "choose_onboarding_skin",
        "confirm_registration",
        "skip_birth_time",
        "edit_onboarding_data",
        "set_skin",
        "buy_skin",
        "buy",
        "confirm_buy",
        "gen_pdf",
        "use_section",
        "admin_cmd",
        "admin_nav",
        "admin_user_op",
    }
    is_fast_nav = (
        payload.get("cmd") in FAST_NAV_CMDS
        or "spread_card" in payload
        or "oracle_card" in payload
    )

    if not skip_lock:
        if not is_fast_nav:
            if await check_throttle(vk_id):
                return

        # Для защиты от дребезга нажатий кнопок лок 3с (для любых UI-действий)
        # Тяжелые операции (генерация ИИ) управляются собственными gen_lock
        lock_ttl = 3
        if not await acquire_lock(vk_id, ttl=lock_ttl):
            logger.warning(
                f"Could not acquire lock for vk_id={vk_id} in message_event_handler (is_fast_nav={is_fast_nav})"
            )
            return
    try:
        if not vk_id or not payload:
            return
        cmd = payload.get("cmd")

        # Трекинг активности и кликов: асинхронно в фоне, без блокировки интерфейса и без инвалидации кэша профиля
        async def _track_stats_async(uid: int, current_user: dict | None):
            try:
                if not current_user:
                    current_user = await get_user(uid)
                if not current_user:
                    return
                p_stats = current_user.get("purchased_sections") or {}
                p_stats["stats_clicks"] = p_stats.get("stats_clicks", 0) + 1

                now_stats = datetime.datetime.now(datetime.timezone.utc)
                last_stats_at_str = p_stats.get("stats_last_action_at")
                if last_stats_at_str:
                    try:
                        last_stats_at = datetime.datetime.fromisoformat(
                            last_stats_at_str.replace("Z", "+00:00")
                        )
                        diff_stats = (now_stats - last_stats_at).total_seconds()
                        if diff_stats < 600:
                            p_stats["stats_total_seconds"] = (
                                p_stats.get("stats_total_seconds", 0) + diff_stats
                            )
                    except Exception:
                        pass

                p_stats["stats_last_action_at"] = now_stats.isoformat()
                updates = {
                    "purchased_sections": p_stats,
                    "last_active_date": now_stats.isoformat(),
                }
                # Обновляем локальный in-memory кэш профиля (0 сетевых вызовов к Upstash)
                from database.core import _local_cache_put
                current_user.update(updates)
                _local_cache_put(uid, current_user)
                # Записываем в Supabase без сброса кэша
                await update_user(uid, updates, invalidate_cache=False)
            except Exception as st_err:
                logger.debug(f"Click stats error for {uid}: {st_err}")

        asyncio.create_task(_track_stats_async(vk_id, user_data))
        await asyncio.sleep(0)

        if cmd in ["admin_cmd", "admin_nav", "admin_user_op"]:
            await process_admin_cmd(
                vk_id,
                peer_id,
                payload,
                conversation_message_id=obj.get("conversation_message_id"),
            )
            return
        elif cmd == "admin_cmd_cancel":
            # QA 2026-12: crafted payload открывал админ-консоль любому -
            # проверяем права на входе, а не только внутри FSM-обработчиков
            from modules.utils import ADMIN_ID as _ADMIN_ID_GUARD
            if vk_id != _ADMIN_ID_GUARD:
                return
        elif cmd == "ny2027_gift":
            # Внутри _message_event_handler_wrapped уже держится acquire_lock(vk_id);
            # используем отдельный распределённый ключ для защиты от гонки VK+TG.
            from cache import acquire_distributed_lock, release_distributed_lock
            from database import add_energy

            user_ny = await get_user(vk_id, strict=True)
            if not user_ny:
                await ghost_edit(
                    bot.api,
                    peer_id,
                    "⚠️ Профиль не найден. Напиши «Начать» и попробуй снова.",
                    conversation_message_id=obj.get("conversation_message_id"),
                )
                return

            account_id = str(user_ny.get("account_id") or f"vk_{vk_id}")
            ny_lock = f"ny2027_gift:{account_id}"
            if not await acquire_distributed_lock(ny_lock, ttl=15):
                return
            try:
                user_ny = await get_user(vk_id, strict=True) or user_ny
                purchased_ny = dict(user_ny.get("purchased_sections") or {})
                if purchased_ny.get("ny2027_gift_claimed"):
                    await ghost_edit(
                        bot.api,
                        peer_id,
                        "🎄 Ты уже забрал(а) свой новогодний подарок +2027 ✨!",
                        conversation_message_id=obj.get("conversation_message_id"),
                    )
                    return

                ny_amount = 2027
                now_ny = datetime.datetime.now(datetime.timezone.utc)
                purchased_ny["ny2027_gift_claimed"] = True
                purchased_ny["ny2027_gift_claimed_at"] = now_ny.isoformat()

                credited = await add_energy(vk_id, ny_amount)
                if not credited:
                    new_bal = int(user_ny.get("balance") or 0) + ny_amount
                    await update_user(
                        vk_id,
                        {
                            "balance": new_bal,
                            "purchased_sections": purchased_ny,
                            "last_active_date": now_ny.isoformat(),
                        },
                    )
                    final_bal = new_bal
                else:
                    await update_user(
                        vk_id,
                        {
                            "purchased_sections": purchased_ny,
                            "last_active_date": now_ny.isoformat(),
                        },
                    )
                    refreshed = await get_user(vk_id, strict=True) or user_ny
                    final_bal = int(refreshed.get("balance") or (int(user_ny.get("balance") or 0) + ny_amount))

                kb_ny = Keyboard(inline=True)
                kb_ny.add(Callback("🔮 РАСКЛАДЫ ТАРО", payload={"cmd": "secret_arts_cat", "cat": "tarot_spreads"}), color=KeyboardButtonColor.POSITIVE)
                kb_ny.row()
                kb_ny.add(Callback("🃏 КАРТА ДНЯ", payload={"cmd": "card_of_day_menu"}), color=KeyboardButtonColor.PRIMARY)
                kb_ny.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)

                await ghost_edit(
                    bot.api,
                    peer_id,
                    f"🎄✨ НОВОГОДНИЙ ПОДАРОК ПОЛУЧЕН! ✨🎄\n\n"
                    f"На твой счёт зачислено +{ny_amount} ✨ энергии.\n"
                    f"⚡ Текущий баланс: {final_bal} ✨\n\n"
                    f"С наступающим 2027 годом! Используй энергию на любой расклад, прогноз или разбор 💫",
                    keyboard=kb_ny.get_json(),
                    conversation_message_id=obj.get("conversation_message_id"),
                )
                logger.success(f"🎄 VK NY2027 gift claimed: vk_id={vk_id} +{ny_amount} energy")
            except Exception as e:
                logger.error(f"VK NY2027 gift error for vk_id={vk_id}: {e}")
                await ghost_edit(
                    bot.api,
                    peer_id,
                    "Звёзды сегодня туманны, попробуй через минуту.",
                    conversation_message_id=obj.get("conversation_message_id"),
                )
            finally:
                await release_distributed_lock(ny_lock)
            return
            await set_fsm_state(vk_id, "")
            await show_admin_console(peer_id)
            return

        logger.info(f"message_event_handler triggered by vk_id={vk_id}, cmd={cmd}")

        if cmd == "whisper_fomo_reverify":
            await safe_edit(
                peer_id=peer_id,
                message="✦ ВОССТАНОВЛЕНИЕ КАНАЛА СВЯЗИ...",
                conversation_message_id=obj.get("conversation_message_id"),
            )
            try:
                users_info = await bot.api.users.get(
                    user_ids=[vk_id], fields=["bdate", "city"]
                )
                bdate, city = "", ""
                if users_info:
                    info = users_info[0]
                    bdate = info.bdate or ""
                    if info.city and hasattr(info.city, "title"):
                        city = info.city.title

                if bdate and city:
                    # Если данные в ВК есть, показываем экран подтверждения
                    state_dict = {
                        "step": "confirm_data",
                        "date": bdate,
                        "time": "12:00",
                        "city": city,
                        "conv_id": obj.get("conversation_message_id"),
                    }
                    await set_user_state(vk_id, json.dumps(state_dict))
                    kb = Keyboard(inline=True)
                    kb.add(
                        Callback("✅ ВЕРНО", payload={"cmd": "confirm_registration"}),
                        color=KeyboardButtonColor.POSITIVE,
                    )
                    kb.row().add(
                        Callback(
                            "🔄 ИЗМЕНИТЬ", payload={"cmd": "edit_onboarding_data"}
                        ),
                        color=KeyboardButtonColor.NEGATIVE,
                    )
                    text = (
                        "🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\n"
                        "Я нашла твои данные в системе. Пожалуйста, проверь верны ли они:\n\n"
                        f"☾ Дата: {bdate}\n"
                        f"☾ Город: {city}\n"
                        "☾ Время: 12:00 (по умолчанию)\n\n"
                        "Всё верно?"
                    )
                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message=text,
                        keyboard=kb.get_json(),
                    )
                else:
                    # Если данных нет, просим ввести вручную
                    await set_user_state(
                        vk_id,
                        json.dumps(
                            {
                                "step": "waiting_birth_date",
                                "conv_id": obj.get("conversation_message_id"),
                            }
                        ),
                    )
                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nДля восстановления Шепота звезд мне нужны твои данные. Напиши свою ДАТУ рождения (например, 15.04.1990):",
                    )
            except Exception as e:
                logger.error(f"Error in whisper_fomo_reverify: {e}")
                await set_user_state(
                    vk_id,
                    json.dumps(
                        {
                            "step": "waiting_birth_date",
                            "conv_id": obj.get("conversation_message_id"),
                        }
                    ),
                )
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nНе удалось получить данные автоматически. Напиши свою ДАТУ рождения (например, 15.04.1990):",
                )
        elif cmd == "retry_registration":
            state_dict = await get_fsm_step(vk_id) or {}
            original_intent = state_dict.get("original_intent")
            new_state = {
                "step": "waiting_birth_date",
                "conv_id": obj.get("conversation_message_id"),
            }
            if original_intent:
                new_state["original_intent"] = original_intent
            # QA 2026-12: не теряем голый target_section (путь Карты Судьбы
            # до фикса жил только на нём) при перезапуске ввода данных
            if state_dict.get("target_section"):
                new_state["target_section"] = state_dict["target_section"]
            await set_user_state(vk_id, json.dumps(new_state))
            await safe_edit(
                peer_id=peer_id,
                message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nДавай попробуем еще раз. Напиши свою ДАТУ рождения (например, 15.04.1990):",
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "edit_onboarding_data":
            state_dict = await get_fsm_step(vk_id) or {}
            original_intent = state_dict.get("original_intent")
            new_state = {
                "step": "waiting_birth_date",
                "conv_id": obj.get("conversation_message_id"),
            }
            if original_intent:
                new_state["original_intent"] = original_intent
            # QA 2026-12: не теряем голый target_section (путь Карты Судьбы
            # до фикса жил только на нём) при перезапуске ввода данных
            if state_dict.get("target_section"):
                new_state["target_section"] = state_dict["target_section"]
            await set_user_state(vk_id, json.dumps(new_state))
            await safe_edit(
                peer_id=peer_id,
                message="Хорошо, давай начнем сначала. Напиши свою ДАТУ рождения (например, 15.04.1990):",
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "confirm_registration":
            state_dict = await get_fsm_step(vk_id)
            if not state_dict or state_dict.get("step") != "confirm_data":
                # Fallback to temp birth data from Redis or user profile
                from cache import get_temp_birth_data
                temp_data = await get_temp_birth_data(vk_id)
                if not temp_data:
                    user_data = await get_user(vk_id)
                    if user_data and user_data.get("core_profile"):
                        cp = user_data.get("core_profile", "").strip()
                        parts = cp.split(maxsplit=2)
                        if len(parts) >= 3:
                            temp_data = {"date": parts[0], "time": parts[1], "city": parts[2]}
                        elif len(parts) == 2:
                            temp_data = {"date": parts[0], "time": "12:00", "city": parts[1]}
                        elif len(parts) == 1:
                            temp_data = {"date": parts[0], "time": "12:00", "city": ""}

                if temp_data and temp_data.get("date"):
                    state_dict = {
                        "step": "confirm_data",
                        "date": temp_data.get("date"),
                        "time": temp_data.get("time", "12:00"),
                        "city": temp_data.get("city", "")
                    }
                else:
                    await set_user_state(vk_id, json.dumps({"step": "waiting_birth_date"}))
                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nДавай начнем сначала. Напиши свою ДАТУ рождения (например, 15.04.1990):",
                    )
                    return

            date, time, city = (
                state_dict.get("date"),
                state_dict.get("time"),
                state_dict.get("city"),
            )
            original_intent = state_dict.get("original_intent")

            await safe_edit(
                peer_id=peer_id,
                message="✦ СИНХРОНИЗАЦИЯ С МАТРИЦЕЙ...",
                conversation_message_id=obj.get("conversation_message_id"),
            )

            # Сохраняем в Redis на 24 часа
            from cache import set_temp_birth_data

            await set_temp_birth_data(vk_id, {"date": date, "time": time, "city": city})

            core_profile = f"{date} {time} {city}"
            await redis_client.set(f"user:core_profile:{vk_id}", core_profile, ex=86400)

            user = await get_user(vk_id)
            updates = {"is_registered": True, "core_profile": core_profile}

            # Начисляем приветственный бонус если еще не получал
            if user and not user.get("welcome_bonus_received"):
                updates["balance"] = (user.get("balance", 0) or 0) + 50
                updates["welcome_bonus_received"] = True

            # Сбрасываем флаг FOMO при любой успешной регистрации/обновлении данных
            purchased = user.get("purchased_sections", {}) if user else {}
            purchased["whisper_fomo_sent"] = False
            updates["purchased_sections"] = purchased

            # Сохраняем всё одним запросом в Supabase. FSM очищаем только после
            # подтвержденной записи, чтобы человек мог повторить действие без
            # повторного ввода даты, времени и города.
            saved_user = await update_user(vk_id, updates)
            if not saved_user:
                retry_kb = Keyboard(inline=True)
                retry_kb.add(
                    Callback("🔄 ПОВТОРИТЬ", payload={"cmd": "confirm_registration"}),
                    color=KeyboardButtonColor.PRIMARY,
                )
                retry_kb.row().add(
                    Callback("✏️ ИЗМЕНИТЬ", payload={"cmd": "edit_onboarding_data"}),
                    color=KeyboardButtonColor.SECONDARY,
                )
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message=(
                        "Звезды сегодня туманны, и профиль пока не сохранился. "
                        "Твои данные остались на месте. Нажми «ПОВТОРИТЬ» через минуту."
                    ),
                    keyboard=retry_kb.get_json(),
                )
                logger.error(f"Регистрация не сохранена для vk_id={vk_id}")
                return

            await set_user_state(vk_id, "")
            user = saved_user

            if date and time and city:
                purchased = user.get("purchased_sections", {}) if user else {}
                used_skins = purchased.get("used_skins", [])
                if len(used_skins) >= 3:
                    from modules.skins import unlock_skin

                    await unlock_skin(bot.api, vk_id, "cleopatra")

            # РЕЗОЛВ ОРИГИНАЛЬНОГО НАМЕРЕНИЯ
            if original_intent:
                oi_cmd = original_intent.get("cmd")
                if oi_cmd in [
                    "buy",
                    "gen_pdf",
                    "view_history",
                    "buy_destiny_card",
                    "card_of_day",
                ]:
                    # Рекурсивно вызываем обработчик для команд, обрабатываемых в этом файле
                    event_for_oi = event.copy()
                    event_for_oi["object"]["payload"] = original_intent
                    return await _message_event_handler_wrapped(
                        event_for_oi, skip_lock=True
                    )
                elif oi_cmd == "process_payment_and_generate":
                    return await process_payment_and_generate(
                        vk_id, original_intent.get("section")
                    )
                elif oi_cmd == "execute_generation":
                    return await execute_generation(
                        vk_id,
                        peer_id,
                        original_intent.get("target_section"),
                        original_intent.get("partner_name"),
                        original_intent.get("partner_date"),
                        card_id=original_intent.get("card_id"),
                        card_data=original_intent.get("card_data"),
                        conversation_message_id=obj.get("conversation_message_id"),
                    )

            # Если мы пришли сюда из процесса покупки (старый формат), переходим к сдвигу колоды
            if target_section := state_dict.get("target_section"):
                # Сохраняем остальные метаданные при переходе к сдвигу
                state_dict["step"] = "global_cut"
                await set_user_state(vk_id, json.dumps(state_dict))
                kb = Keyboard(inline=True).add(
                    Callback("✦ СДВИНУТЬ КОЛОДУ", payload={"cmd": "global_cut", "target": target_section}),
                    color=KeyboardButtonColor.SECONDARY,
                )
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="✨ ДАННЫЕ ПРИНЯТЫ. ТЕПЕРЬ ШАГ 2 ИЗ 3: СИНХРОНИЗАЦИЯ.\n\nЖми кнопку ниже.",
                    keyboard=kb.get_json(),
                )
                return

            from modules.registration import send_onboarding_teaser

            user = await get_user(vk_id)
            if user:
                purchased = user.get("purchased_sections", {})
                purchased["conversion_step"] = "onboarded"
                await update_user(vk_id, {"purchased_sections": purchased})
            await send_onboarding_teaser(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "use_section":
            target_section = payload.get("key")
            user = await get_user(vk_id)
            if user and target_section:
                purchased = user.get("purchased_sections", {})
                has_access = purchased.get(target_section)
                if target_section in ["sex", "money", "shadow", "final"]:
                    if purchased.get("all") or user.get("has_full_chart"):
                        has_access = True

                # Проверка VIP-безлимита (не распространяется на каталог «Тайные искусства»).
                # palmistry/dream исключены из секретных искусств: тариф VIP обещает
                # "Полный безлимит на Сонник и Хиромантию" (QA-аудит 2026-11)
                from modules.utils.logic import is_vip_unlimited
                secret_arts_keys = {"oculomancy", "sigil", "alchemist", "karma", "totem", "astro_geo", "egyptian_oracle", "shadow_oracle", "chrono", "charoslov"}
                if is_vip_unlimited(user) and target_section not in secret_arts_keys:
                    has_access = True

                if has_access:
                    if target_section == "synastry":
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_synastry_name"})
                        )
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="ДЛЯ АНАЛИЗА СОЮЗА НАПИШИ ИМЯ ПАРТНЕРА:",
                        )
                        return
                    if target_section == "dream":
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_dream_text"})
                        )
                        msg = (
                            "✅ Оплата прошла.\n\n"
                            "Расскажи мне свой сон подробным текстом.\n\n"
                            "Можно добавить:\n"
                            "- Когда приснился (дата/время)\n"
                            "- Настроение после пробуждения\n"
                            "- Любые важные детали\n\n"
                            "Чем подробнее опишешь - тем точнее будет разбор."
                        )
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message=msg,
                        )
                        return
                    if target_section == "palmistry":
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_palmistry_photos"})
                        )
                        msg = (
                            "✨ ДЛЯ НОВОГО АНАЛИЗА ПРИШЛИ ДВЕ ФОТОГРАФИИ ЛАДОНЕЙ:\n\n"
                            "• Левая ладонь\n"
                            "• Правая ладонь\n\n"
                            "Убедись, что линии четко видны."
                        )
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message=msg,
                        )
                        return
                    if target_section == "oracle":
                        # We need to trigger the oracle question handler
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_oracle_question"})
                        )
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="НАПИШИ СВОЙ ВОПРОС СУДЬБЕ:",
                        )
                        return
                    # QA 2026-12: pending-услуги после оплаты ждут ввод (фото/
                    # желание/гео/квиз). Раньше повторный тап карточки услуги
                    # превращал ожидание в global_cut - генерация уходила без
                    # свежего ввода. Зеркалим пост-оплата стейты из logic.py.
                    if target_section == "oculomancy":
                        await set_user_state(vk_id, "waiting_oculomancy_photo")
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="👁 Для ритуала Окуломантии пришли крупное фото своего глаза:\n\n• Хорошее освещение и чёткость узора радужки\n• Смотри прямо в камеру",
                        )
                        return
                    if target_section == "sigil":
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_sigil_wish"})
                        )
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="🎨 Сигил-Мастер: напиши своё желание одной фразой - по нему построю знак и его активацию:",
                        )
                        return
                    if target_section == "astro_geo":
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_geo_location"})
                        )
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="🌍 Астро-картография: напиши город, с которым связана твоя энергия (где родился или живёшь):",
                        )
                        return
                    if target_section == "totem":
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_totem_step1"})
                        )
                        from modules.keyboards import totem_quiz_step1_kb

                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="🐾 АКТИВАЦИЯ ТОТЕМНОГО ПРОВОДНИКА\n\nНачнем шаманский медитативный квиз. Выбери время суток, когда твоя внутренняя сила ощущается наиболее мощно:",
                            keyboard=totem_quiz_step1_kb(),
                        )
                        return
                    if target_section == "karma":
                        await set_user_state(
                            vk_id, json.dumps({"step": "waiting_karma_step1"})
                        )
                        from modules.keyboards import karma_quiz_step1_kb

                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="🧬 КАРМИЧЕСКИЙ НАВИГАТОР\n\nЗапускаю синхронизацию с хрониками прошлых жизней. Выбери сакральный символ, который притягивает твой взгляд в этот миг:",
                            keyboard=karma_quiz_step1_kb(),
                        )
                        return

                    await set_user_state(
                        vk_id,
                        json.dumps(
                            {"step": "global_cut", "target_section": target_section}
                        ),
                    )
                    kb = Keyboard(inline=True).add(
                        Callback("✦ СДВИНУТЬ КОЛОДУ", payload={"cmd": "global_cut", "target": target_section}),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message="ШАГ 2 ИЗ 3: СИНХРОНИЗАЦИЯ. Жми кнопку ниже.",
                        keyboard=kb.get_json(),
                    )
                else:
                    # Если доступа нет, показываем карточку услуги в каталоге
                    await show_services(
                        vk_id,
                        peer_id,
                        0,
                        edit_msg_id=obj.get("conversation_message_id"),
                        is_catalog=True,
                        target_key=target_section,
                    )
        elif cmd == "main_menu":
            from database import add_event

            asyncio.create_task(add_event(vk_id, "menu_open"))
            user = await get_user(vk_id)
            if not user:
                return

            # Ежедневный бонус при каждом открытии меню
            from modules.utils.logic import check_and_give_daily_bonus

            await check_and_give_daily_bonus(vk_id, user, peer_id)

            # Сбрасываем стейты (в т.ч. поддержку)
            await set_user_state(vk_id, "")

            from modules.keyboards import main_menu_kb

            kb_json = main_menu_kb(vk_id, user)

            first_name = user.get("first_name") or "Адепт"
            balance = int(user.get("balance", 0) or 0)
            active_skin = user.get("active_skin", "olesya")

            from modules.utils.logic import calculate_user_rank

            level, rank = calculate_user_rank(user)

            from modules.utils.consts import SKIN_STATUS_PHRASES

            status_phrase = SKIN_STATUS_PHRASES.get(active_skin, "Система готова.")

            # Кэширование динамического статуса (случайный из базы)
            cache_key = f"dynamic_status:{vk_id}"
            cached_status = await redis_client.get(cache_key)
            if cached_status:
                status_phrase = cached_status
            else:
                try:
                    status_phrase = random.choice(MYSTIC_STATUS_PHRASES)
                    await redis_client.set(cache_key, status_phrase, ex=21600)
                except:
                    pass

            # Визуальный стрик (Лунный цикл)
            visit_streak = user.get("visit_streak", 0)
            moons = ["🌑", "🌘", "🌗", "🌖", "🌕", "✨", "🔥"]
            streak_visual = "".join(
                moons[i % len(moons)] if i < visit_streak else "○" for i in range(7)
            )

            main_menu_text = (
                "✦ АНТИ-ТАР ✦\n\n"
                f"Привет, {first_name}!\n"
                f"Уровень {level} • {rank} ⭐ {balance} Энергии\n"
                f"Цикл: {streak_visual} ({visit_streak} дн.)\n\n"
                f"🔮 {status_phrase}"
            )

            att = await upload_local_photo(
                bot.api, "uslugi/main_menu.jpeg", peer_id=vk_id
            )

            await ghost_edit(
                bot.api,
                peer_id,
                message=main_menu_text,
                keyboard=kb_json,
                attachment=att,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "card_of_day_menu":
            from database import add_event

            asyncio.create_task(add_event(vk_id, "daily_card_view"))
            await card_of_day_logic(
                vk_id,
                peer_id,
                skip_lock=True,
                event_id=event_id,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd in ["services_menu", "secret_arts_menu"]:
            from modules.keyboards import services_menu_kb

            text = "🔮 ВИТРИНА УСЛУГ И ТАЙНЫХ ЗНАНИЙ\n\nДобро пожаловать в единую обитель откровений Анти-Таро. Здесь все наши услуги разложены по тематическим Кабинетам для удобства вашего духовного поиска."
            att = await upload_local_photo(
                bot.api, "uslugi/main_menu.jpeg", peer_id=vk_id
            )
            await ghost_edit(
                bot.api,
                peer_id,
                text,
                keyboard=services_menu_kb(),
                attachment=att,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "situation_menu":
            from modules.keyboards import situation_menu_kb
            text = (
                "🎯 ПОДБОР ПО ВАШЕЙ СИТУАЦИИ\n\n"
                "Выберите тему, которая сейчас волнует больше всего — покажу самые подходящие расклады и разборы:"
            )
            att = await upload_local_photo(bot.api, "uslugi/services.jpeg", peer_id=vk_id)
            await ghost_edit(
                bot.api,
                peer_id,
                text,
                keyboard=situation_menu_kb(),
                attachment=att,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "situation_cat":
            from modules.keyboards import situation_sub_kb
            topic = payload.get("topic", "choice")
            questions = {
                "love": "❤️ ОТНОШЕНИЯ И ЛЮБОВЬ\n\nУточните, что именно сейчас происходит?",
                "money": "💼 РАБОТА, ДЕНЬГИ И ДЕЛА\n\nЧто сейчас для вас важнее всего?",
                "choice": "🤔 СЛОЖНЫЙ ВЫБОР И СОВЕТ\n\nКакой формат ответа вам сейчас ближе?",
                "self": "✨ ПОЗНАТЬ СЕБЯ И СУДЬБУ\n\nЧерез что хотите заглянуть в себя?",
            }
            att = await upload_local_photo(bot.api, "uslugi/services.jpeg", peer_id=vk_id)
            await ghost_edit(
                bot.api,
                peer_id,
                questions.get(topic, questions["choice"]),
                keyboard=situation_sub_kb(topic),
                attachment=att,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "situation_res":
            from modules.keyboards import situation_result_kb
            branch = payload.get("branch", "choice_fast")
            branch_texts = {
                "love_crisis": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• ⚡ Пауза или Конец (400 ✨) — быстрый расклад: есть ли шанс на возврат\n"
                    "• 💔 Скучает ли партнер (700 ✨) — глубокий взгляд на его/её эмоции сейчас"
                ),
                "love_feelings": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 👁 Отношение к Вам (500 ✨) — мысли, чувства и скрытые намерения\n"
                    "• 🔮 Наше Будущее (800 ✨) — как будут развиваться отношения\n"
                    "• 💖 Наши Отношения VIP (1900 ✨) — полный разбор пары на 20 арканов + PDF"
                ),
                "love_search": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 💍 Судьбоносная встреча (400 ✨) — когда и при каких обстоятельствах\n"
                    "• ❤️ Будущая Любовь (1000 ✨) — портрет партнёра и путь к союзу"
                ),
                "love_passion": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 🔥 Страсть и притяжение (1000 ✨) — разбор Венеры и Марса\n"
                    "• ❤️ Совместимость (1500 ✨) — синастрия пары по звёздам\n"
                    "• 💖 Наши Отношения VIP (1900 ✨) — полный VIP-разбор пары + PDF"
                ),
                "money_flow": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 💰 Денежный поток (900 ✨) — точки финансового роста и карьеры\n"
                    "• ✨ Быстрый ответ (100 ✨) — короткий совет по текущей задаче"
                ),
                "money_forecast": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• ⏳ Хроно-прогноз (700 ✨) — удачные дни и пики активности на месяц\n"
                    "• ❄️ Прогноз на сезон (800 ✨) — ключевые события ближайших месяцев\n"
                    "• 🎨 Калейдоскоп событий (1200 ✨) — подробная карта перемен"
                ),
                "money_path": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 🌟 Путь Души (1200 ✨) — предназначение и вектор реализации\n"
                    "• 👑 Новое Я VIP (2900 ✨) — масштабный разбор трансформации + PDF"
                ),
                "choice_yesno": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 🔮 Спроси у звезд (500 ✨) — прямой ответ на ваш конкретный вопрос\n"
                    "• 🃏 Анти-Таро (500 ✨) — трезвый разбор ситуации без розовых очков\n"
                    "• ✨ Быстрый ответ (100 ✨) — экспресс-подсказка на ближайший час"
                ),
                "choice_fast": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• ✨ Быстрый ответ (100 ✨) — короткий совет на ближайший час\n"
                    "• 🔮 Спроси у звезд (500 ✨) — развёрнутый ответ Оракула"
                ),
                "choice_dream": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 🌙 Сонник (1000 ✨) — глубокое толкование символов вашего сна"
                ),
                "choice_oracles": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 📜 Славянский Чарослов (600 ✨) — обереги и ведовские советы\n"
                    "• 🏺 Оракул Египта (700 ✨) — три пророчества из Книги Тота\n"
                    "• 🌑 Теневой Оракул (700 ✨) — скрытые мотивы и ресурс"
                ),
                "self_photo": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• ✋ Хиромантия (1200 ✨) — разбор линий судьбы по фото ладони\n"
                    "• 👁 Окуломантия (1200 ✨) — портрет души по фото радужки глаза"
                ),
                "self_karma": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• 🌑 Теневая сторона (700 ✨) — скрытые страхи и точка силы\n"
                    "• 🧭 Карма-Навигатор (900 ✨) — кармические уроки и ключи\n"
                    "• 🐺 Тотем-Проводник (900 ✨) — ваше животное силы и совет"
                ),
                "self_astro": (
                    "🎯 ПОДОБРАНО ДЛЯ ВАС:\n\n"
                    "• ⚗️ Цифровой Алхимик (700 ✨) — формула личного баланса\n"
                    "• 🗺 Астро-Карты (900 ✨) — лучшие города и места силы для вас\n"
                    "• ✨ Сигил-Мастер (1000 ✨) — личный графический талисман желания"
                ),
            }
            text = branch_texts.get(branch, branch_texts["choice_fast"])
            att = await upload_local_photo(bot.api, "uslugi/services.jpeg", peer_id=vk_id)
            await ghost_edit(
                bot.api,
                peer_id,
                text,
                keyboard=situation_result_kb(branch),
                attachment=att,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "secret_arts_cat":
            cat = payload.get("cat")
            await show_services(
                vk_id,
                peer_id,
                idx=0,
                edit_msg_id=obj.get("conversation_message_id"),
                filter_val=cat,
                is_catalog=True,
            )
        elif cmd == "secret_arts_item":
            key = payload.get("key")

            # В каталоге «Тайные искусства» (600–1200 ✨) флаги all, has_full_chart и tariff_vip
            # НЕ дают бесплатного доступа, энергия списывается со всех без исключений.
            user = await get_user(vk_id)
            if user:
                purchased = user.get("purchased_sections", {}) or {}
                # QA 2026-12: купленная Карта Судьбы живёт под флагом
                # destiny_card_purchased (не destiny_card) - без этого спец-кейса
                # владелец карточки всегда видел экран покупки и платил повторно
                if key == "destiny_card" and purchased.get("destiny_card_purchased"):
                    payload_use = {"cmd": "destiny_card_info"}
                    event_copy = event.copy()
                    event_copy["object"]["payload"] = payload_use
                    return await _message_event_handler_wrapped(
                        event_copy, skip_lock=True
                    )
                # Доступ разрешен только если услуга была только что оплачена разово
                has_access = bool(purchased.get(key, False))
                if has_access:
                    payload_use = {"cmd": "use_section", "key": key}
                    event_copy = event.copy()
                    event_copy["object"]["payload"] = payload_use
                    return await _message_event_handler_wrapped(
                        event_copy, skip_lock=True
                    )

            item_data = {
                "oculomancy": (
                    "👁 ОКУЛОМАНТИЯ: ЗЕРКАЛО ДУШИ",
                    "Пользователь загружает крупное фото своего глаза. ИИ считывает оттенок, узоры радужки и форму разреза, выдавая глубокий психологический портрет, скрытые таланты и «уязвимости» души.\n\nСтоимость: 1200 ✨",
                    "biometrics",
                    1200,
                ),
                "palmistry": (
                    "✋ ХИРОМАНТИЯ",
                    "Чтение судьбы по ладоням. Узнай свой врожденный потенциал и текущую реализацию через глубокий анализ линий твоей руки.\n\nСтоимость: 1200 ✨",
                    "biometrics",
                    1200,
                ),
                "sigil": (
                    "🎨 СИГИЛ-МАСТЕР: ГЕНЕРАТОР ЗНАКОВ УДАЧИ",
                    "Трансформируй свое желание в уникальный графический символ - сигил по древним правилам практической магии. Сохрани его на экран телефона для активации потоков удачи!\n\nСтоимость: 1000 ✨",
                    "artifacts",
                    1000,
                ),
                "alchemist": (
                    "🧪 ЦИФРОВОЙ АЛХИМИК",
                    "Расчет ведущего первоэлемента (Философская Ртуть, Сера или Соль) на основе даты твоего рождения и составление персональной формулы баланса.\n\nСтоимость: 700 ✨",
                    "artifacts",
                    700,
                ),
                "karma": (
                    "🧬 КАРМИЧЕСКИЙ НАВИГАТОР",
                    "Узнай тайну своего предыдущего воплощения, невыполненные кармические долги и получи ключ к решению текущих жизненных трудностей через интерактивный тест.\n\nСтоимость: 900 ✨",
                    "destiny",
                    900,
                ),
                "totem": (
                    "🐾 ТОТЕМНЫЙ ПРОВОДНИК",
                    "Определение твоего священного животного силы через шаманский интерактивный квиз, послание от тотема и советы по использованию его энергии.\n\nСтоимость: 900 ✨",
                    "destiny",
                    900,
                ),
                "astro_geo": (
                    "🗺 АСТРО-КАРТОГРАФИЯ",
                    "Анализ влияния планетарных линий на земную географию. Введи город или страну и узнай, принесет ли это место тебе богатство, любовь или испытания.\n\nСтоимость: 900 ✨",
                    "destiny",
                    900,
                ),
                "egyptian_oracle": (
                    "🏺 ДРЕВНИЙ ЕГИПЕТСКИЙ ОРАКУЛ",
                    "Свитки Судьбы из Книги Тота. Три священных пророчества древних богов Гелиополя, раскрывающие векторы твоего триумфа.\n\nСтоимость: 700 ✨",
                    "oracles",
                    700,
                ),
                "shadow_oracle": (
                    "👤 ТЕНЕВОЙ ОРАКУЛ ЛИЛИТ",
                    "Встреча со своими истинными, подавленными желаниями и теневой стороной личности по концепции Юнга. Трансформируй своих демонов в огромный ресурс силы.\n\nСтоимость: 700 ✨",
                    "oracles",
                    700,
                ),
                "chrono": (
                    "⏱ ХРОНО-ПРОГНОЗ",
                    "Расчет личных 'ведьминских часов' и пиков мистической активности на месяц вперед. Идеальный эзотерический тайм-менеджмент.\n\nСтоимость: 700 ✨",
                    "oracles",
                    700,
                ),
                "charoslov": (
                    "🌾 СЛАВЯНСКИЙ ЧАРОСЛОВ",
                    "Старообрядческие заговоры, обереги и индивидуальные ведовские практики защиты/привлечения блага на сегодняшний день.\n\nСтоимость: 600 ✨",
                    "oracles",
                    600,
                ),
                "synastry": (
                    "❤️ СОВМЕСТИМОСТЬ",
                    "Глубокий анализ ваших отношений по звездам. Узнайте, созданы ли вы друг для друга, какие кармические задачи стоят перед вами как парой, а также раскройте потенциал вашей сексуальной и эмоциональной связи.\n\nСтоимость: 1500 ✨",
                    "energy_sync",
                    1500,
                ),
                "destiny_card": (
                    "⭐ КАРТА СУДЬБЫ",
                    "Твой главный жизненный путь на всю жизнь. Самый важный разбор в твоем профиле, определяющий твой архетип, предназначение и кармические задачи.\n\nСтоимость: 1500 ✨",
                    "energy_sync",
                    1500,
                ),
                "dream": (
                    "🌙 СОННИК",
                    "Толкование твоих снов через призму архетипов и символов. Узнай, что хочет сказать твое подсознание, и расшифруй тайные знаки ночи.\n\nСтоимость: 1000 ✨",
                    "energy_sync",
                    1000,
                ),
                "sex": (
                    "🔥 СЕКСУАЛЬНОСТЬ",
                    "Погружение в мир твоих истинных чувств, желаний и сексуального потенциала через анализ твоих планет страсти.\n\nСтоимость: 1000 ✨",
                    "energy_sync",
                    1000,
                ),
                "money": (
                    "💰 ДЕНЕЖНЫЙ ПОТОК",
                    "Раскрой свой путь к финансовой свободе, сильные и слабые стороны в материальном мире и способы привлечения изобилия.\n\nСтоимость: 900 ✨",
                    "energy_sync",
                    900,
                ),
                "shadow": (
                    "👹 ВАШИ ДЕМОНЫ / ТЕНЬ",
                    "Встреча с тем, что скрыто в глубине тебя. Осознание и принятие своей теневой стороны для обретения целостности.\n\nСтоимость: 700 ✨",
                    "energy_sync",
                    700,
                ),
                "final": (
                    "🧭 ВАШ ПУТЬ В ЖИЗНИ",
                    "Главный вектор твоей жизни, долгосрочные цели и предназначение души в этом воплощении.\n\nСтоимость: 1200 ✨",
                    "energy_sync",
                    1200,
                ),
                "oracle": (
                    "🔮 СПРОСИ У ЗВЕЗД",
                    "Ответ на твой самый важный и волнующий вопрос от звездного Оракула.\n\nСтоимость: 500 ✨",
                    "energy_sync",
                    500,
                ),
                "antitaro": (
                    "🃏 АНТИ-ТАРО",
                    "Честный, трезвый взгляд на ситуацию без розовых очков и иллюзий.\n\nСтоимость: 500 ✨",
                    "energy_sync",
                    500,
                ),
                "micro_insight": (
                    "✨ МИКРО-ИНСАЙТ",
                    "Быстрый и точный совет от твоего персонального Проводника на ближайший час.\n\nСтоимость: 100 ✨",
                    "energy_sync",
                    100,
                ),
            }
            item_att = None
            if key in TAROT_SPREADS:
                sp = TAROT_SPREADS[key]
                title = sp["title"]
                desc = f"{sp['desc']}\n\nПозиций карт: {sp['cards_count']}\nСтоимость: {sp['cost']} ✨ ({sp['price_rub']})"
                cat = "tarot_spreads"
                cost = sp["cost"]
                item_att = await upload_local_photo(bot.api, sp["image_name"], peer_id=vk_id)
            else:
                title, desc, cat, cost = item_data.get(
                    key, ("Услуга", "Описание", "biometrics", 700)
                )

            # Все 10 услуг каталога «Тайные искусства» требуют списания энергии
            user = await get_user(vk_id)

            kb = Keyboard(inline=True)
            kb.add(
                Callback(
                    "✅ АКТИВИРОВАТЬ РИТУАЛ",
                    payload={"cmd": "confirm_buy", "type": "service", "key": key},
                ),
                color=KeyboardButtonColor.POSITIVE,
            )
            kb.row()
            back_branch = payload.get("back_branch")
            if back_branch:
                kb.add(
                    Callback(
                        "⬅️ К ПОДБОРКЕ", payload={"cmd": "situation_res", "branch": back_branch}
                    ),
                    color=KeyboardButtonColor.SECONDARY,
                )
            else:
                kb.add(
                    Callback(
                        "⬅️ НАЗАД В КАБИНЕТ", payload={"cmd": "secret_arts_cat", "cat": cat}
                    ),
                    color=KeyboardButtonColor.SECONDARY,
                )

            att = item_att or await upload_local_photo(
                bot.api, "uslugi/services.jpeg", peer_id=vk_id
            )
            await ghost_edit(
                bot.api,
                peer_id,
                f"✨ {title}\n\n{desc}",
                keyboard=kb.get_json(),
                attachment=att,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "totem_quiz_s1":
            val = payload.get("val")
            await set_user_state(
                vk_id, json.dumps({"step": "waiting_totem_step2", "time_of_day": val})
            )
            from modules.keyboards import totem_quiz_step2_kb

            await ghost_edit(
                bot.api,
                peer_id,
                "🐾 Шаг 2 из 2: Стихия силы\n\nВыбери природную стихию твоего духа:",
                keyboard=totem_quiz_step2_kb(),
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "totem_quiz_s2":
            val = payload.get("val")
            state = await get_fsm_step(vk_id)
            # QA 2026-12: финал квиза только из шага 2, без дефолтов из пустоты
            if not state or state.get("step") != "waiting_totem_step2":
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="🐾 Этот шаг квиза уже пройден или недоступен. Открой Тотемный проводник в Каталоге.",
                )
                return
            time_of_day = state.get("time_of_day", "☀️ Полдень")
            await set_user_state(vk_id, "")

            conv_id = obj.get("conversation_message_id")
            await ghost_edit(
                bot.api,
                peer_id,
                "✦ РИТУАЛ ТОТЕМА НАЧАТ. СОЕДИНЯЮ СИЛЫ ПРИРОДЫ...",
                keyboard=Keyboard(inline=True).get_json(),
                conversation_message_id=conv_id,
            )
            asyncio.create_task(
                execute_generation(
                    vk_id,
                    peer_id,
                    "totem",
                    partner_name="",
                    partner_date=f"Время силы: {time_of_day}, Стихия: {val}",
                    conversation_message_id=conv_id,
                )
            )
        elif cmd == "karma_quiz_s1":
            val = payload.get("val")
            await set_user_state(
                vk_id, json.dumps({"step": "waiting_karma_step2", "symbol": val})
            )
            from modules.keyboards import karma_quiz_step2_kb

            await ghost_edit(
                bot.api,
                peer_id,
                "🧬 Шаг 2 из 2: Цвет ауры\n\nВыбери преобладающий цвет твоей ауры в этот миг:",
                keyboard=karma_quiz_step2_kb(),
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "karma_quiz_s2":
            val = payload.get("val")
            state = await get_fsm_step(vk_id)
            # QA 2026-12: финал квиза только из шага 2, без дефолтов из пустоты
            if not state or state.get("step") != "waiting_karma_step2":
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="🧬 Этот шаг квиза уже пройден или недоступен. Открой Кармический навигатор в Каталоге.",
                )
                return
            symbol = state.get("symbol", "✵ Руна")
            await set_user_state(vk_id, "")

            conv_id = obj.get("conversation_message_id")
            await ghost_edit(
                bot.api,
                peer_id,
                "✦ СВЯЗЬ С ХРОНИКАМИ ПРОШЛОГО НАСТРОЕНА. СЧИТЫВАЮ КАРМУ...",
                keyboard=Keyboard(inline=True).get_json(),
                conversation_message_id=conv_id,
            )
            asyncio.create_task(
                execute_generation(
                    vk_id,
                    peer_id,
                    "karma",
                    partner_name="",
                    partner_date=f"Выбранный символ: {symbol}, Цвет ауры: {val}",
                    conversation_message_id=conv_id,
                )
            )
        elif cmd == "profile_menu":
            from modules.profile.views import show_profile_logic

            await show_profile_logic(
                vk_id=vk_id,
                peer_id=peer_id,
                skip_lock=True,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "shadow_mirror":
            user = await get_user(vk_id)
            user_name = user.get("first_name", "Искатель") if user else "Искатель"
            purchased = user.get("purchased_sections", {}) if user else {}
            has_bonus = purchased.get("shadow_mirror_bonus_received", False)

            # FIX (аудит 2026-11-10): карточка зеркала в системный temp, не в cards/
            card_path = os.path.join(tempfile.gettempdir(), f"mirror_{vk_id}.png")
            att = None
            try:
                # to_thread: Pillow-рендер не должен блокировать event loop
                await asyncio.to_thread(
                    generate_shadow_mirror_card, vk_id, user_name, "Страж Глубин", card_path
                )
                att = await upload_local_photo(bot.api, card_path, peer_id=peer_id)
            finally:
                if os.path.exists(card_path):
                    try:
                        os.remove(card_path)
                    except Exception as e:
                        logger.error(f"Error removing mirror card: {e}")

            kb = Keyboard(inline=True)
            if not has_bonus:
                kb.add(Callback("🔄 ПРОВЕРИТЬ РЕПОСТ (+300 ✨)", payload={"cmd": "check_shadow_repost"}), color=KeyboardButtonColor.POSITIVE).row()
            kb.add(Callback("🏠 ГЛАВНОЕ МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)

            msg = (
                "✦ ВИРАЛЬНОЕ ЗЕРКАЛО ТЕНИ ✦\n\n"
                "Твоя персональная карточка матрицы сформирована!\n"
                "Опубликуй эту карточку или запись себе на стену ВКонтакте и нажми кнопку ниже.\n\n"
                "🎁 За подтвержденный репост на твой баланс будет зачислено +300 ✨ Энергии!"
            )
            await bot.api.messages.send(
                peer_id=peer_id,
                message=msg,
                attachment=att,
                keyboard=kb.get_json(),
                random_id=random.getrandbits(63)
            )

        elif cmd == "check_shadow_repost":
            user = await get_user(vk_id)
            if not user:
                return
            purchased = user.get("purchased_sections", {})
            if purchased.get("shadow_mirror_bonus_received"):
                await bot.api.messages.send(
                    peer_id=peer_id,
                    message="✨ Бонус +300 ✨ за репост «Зеркала Тени» уже был зачислен ранее на твой баланс!",
                    random_id=random.getrandbits(63)
                )
                return

            is_reposted = False
            try:
                wall_items = await bot.api.wall.get(owner_id=vk_id, count=10)
                if wall_items and hasattr(wall_items, "items"):
                    for item in wall_items.items:
                        copy_hist = getattr(item, "copy_history", None)
                        if copy_hist:
                            is_reposted = True
                            break
                        post_text = (getattr(item, "text", "") or "").lower()
                        if "анти-тар" in post_text or "зеркало тени" in post_text:
                            is_reposted = True
                            break
            except Exception as e:
                logger.warning(f"Error checking user wall via VK API: {e}")
                is_reposted = False

            if is_reposted:
                from database import add_energy
                await add_energy(vk_id, 300)
                purchased["shadow_mirror_bonus_received"] = True
                await update_user(vk_id, {"purchased_sections": purchased})
                await bot.api.messages.send(
                    peer_id=peer_id,
                    message="🎉 РЕПОСТ ПОДТВЕРЖДЕН!\n\nНа твой баланс начислено +300 ✨ Энергии звезд. Используй ее для раскрытия сакральных глубин в каталоге услуг!",
                    random_id=random.getrandbits(63)
                )
            else:
                kb = Keyboard(inline=True)
                kb.add(Callback("🔄 ПРОВЕРИТЬ СНОВА", payload={"cmd": "check_shadow_repost"}), color=KeyboardButtonColor.POSITIVE).row()
                kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)
                await bot.api.messages.send(
                    peer_id=peer_id,
                    message="🛑 Репост пока не найден на твоей стене.\nСделай репост карточки или записи сообщества к себе на стену и нажми кнопку проверки снова!",
                    keyboard=kb.get_json(),
                    random_id=random.getrandbits(63)
                )
        elif cmd == "natal_chart_menu":
            # Мёртвая ветка удалена (QA-аудит 2026-11): get_natal_chart_inline_keyboard
            # не существует - ImportError при гипотетическом клике. Никакая
            # клавиатура эту команду не отправляла.
            await safe_edit(
                peer_id=peer_id,
                message="🔮 Раздел переехал - смотри Каталог услуг.",
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "history_menu":
            from database import add_event

            asyncio.create_task(add_event(vk_id, "history_open"))
            from modules.profile.views import show_history_logic

            await show_history_logic(
                vk_id=vk_id,
                peer_id=peer_id,
                page=payload.get("page", 0),
                skip_lock=True,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "view_history":
            from modules.profile.views import show_history_item_logic

            await show_history_item_logic(
                vk_id=vk_id,
                peer_id=peer_id,
                idx=payload.get("idx", 0),
                skip_lock=True,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "admin_console":
            from modules.utils import ADMIN_ID as _ADMIN_ID_GUARD2
            if vk_id != _ADMIN_ID_GUARD2:
                return
            await show_admin_console(
                peer_id, conversation_message_id=obj.get("conversation_message_id")
            )
        elif cmd == "guide_menu" or cmd == "guide":
            await show_guide_logic(
                vk_id,
                peer_id,
                skip_lock=True,
                conversation_message_id=conv_id
                if (conv_id := obj.get("conversation_message_id"))
                else None,
            )
        elif cmd == "guide_energy":
            await show_guide_energy_logic(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                skip_lock=True,
            )
        elif cmd == "guide_services":
            await show_guide_services_logic(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                skip_lock=True,
            )
        elif cmd == "guide_syndicate":
            await show_guide_syndicate_logic(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                skip_lock=True,
            )
        elif cmd == "guide_grimoire":
            await show_guide_grimoire_logic(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                skip_lock=True,
            )
        elif cmd == "service_page":
            await show_services(
                vk_id,
                peer_id,
                payload.get("idx", 0),
                edit_msg_id=obj.get("conversation_message_id"),
                filter_val=payload.get("filter"),
                is_catalog=True,
            )
        elif cmd == "tariff_page":
            await show_tariffs(
                vk_id,
                peer_id,
                payload.get("idx", 0),
                edit_msg_id=obj.get("conversation_message_id"),
            )
        elif cmd == "skin_page":
            await settings_choose_character(
                vk_id=vk_id,
                peer_id=peer_id,
                skip_lock=True,
                idx=payload.get("idx", 0),
                edit_msg_id=obj.get("conversation_message_id"),
            )
        elif cmd in ["set_skin", "buy_skin"]:
            await process_skin_action_logic(
                vk_id=vk_id,
                peer_id=peer_id,
                skip_lock=True,
                payload=payload,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "card_of_day":
            await card_of_day_logic(
                vk_id,
                peer_id,
                skip_lock=True,
                event_id=event_id,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "retry_generation":
            # Не сбрасываем стейт при повторе, а даем execute_generation отработать.
            # execute_generation сам почистит стейт если нужно, или переведет в новый.
            asyncio.create_task(
                execute_generation(
                    vk_id,
                    peer_id,
                    payload.get("section"),
                    payload.get("p_name", ""),
                    payload.get("p_date", ""),
                    card_id=payload.get("c_id"),
                    conversation_message_id=obj.get("conversation_message_id"),
                )
            )
        elif cmd == "quick_start_card":
            u_qs = await get_user(vk_id, strict=True) or {}
            qs_updates = {"active_skin": u_qs.get("active_skin") or "olesya", "is_registered": True}
            if not u_qs.get("welcome_bonus_received"):
                qs_updates["balance"] = int(u_qs.get("balance") or 0) + 350
                qs_updates["welcome_bonus_received"] = True
            await update_user(vk_id, qs_updates)
            await set_user_state(vk_id, "")
            await card_of_day_logic(
                vk_id,
                peer_id,
                skip_lock=True,
                event_id=event_id,
                conversation_message_id=obj.get("conversation_message_id"),
            )
            return
        elif cmd == "choose_onboarding_skin":
            from modules import registration as reg_mod

            await reg_mod.process_onboarding_skin_logic(
                vk_id,
                peer_id,
                payload.get("skin"),
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "gen_pdf":
            section, card_id = payload.get("section", "report"), payload.get("card", "")
            user = await get_user(vk_id)
            if not user:
                return

            from cache import get_latest_reading, get_readings_history

            latest_reading = await get_latest_reading(vk_id)
            latest_data = {}
            if latest_reading:
                latest_data = latest_reading.get("data") or {}
                if not isinstance(latest_data, dict):
                    latest_data = {}
                if "text" not in latest_data and latest_reading.get("text"):
                    latest_data["text"] = latest_reading.get("text")
                if not latest_data and latest_reading.get("text"):
                    latest_data = {"text": latest_reading.get("text")}

            if not latest_data or "text" not in latest_data:
                # Прямая загрузка из Supabase latest_reading_text или readings_history.
                # Текст с пометкой is_teaser НЕ отдаем: это неоплаченный Hook&Pay
                # тизер платного разбора (аудит 2026-11)
                _lr_data = user.get("latest_reading_data") or {}
                if user.get("latest_reading_text") and not (
                    isinstance(_lr_data, dict) and _lr_data.get("is_teaser")
                ):
                    latest_data = {"text": user.get("latest_reading_text")}
                else:
                    user_history = user.get("readings_history") or []
                    for item in reversed(user_history):
                        if isinstance(item, dict) and (item.get("section") == section or not section or section == "report"):
                            t = item.get("text") or (item.get("data", {}).get("text") if isinstance(item.get("data"), dict) else None)
                            if t:
                                latest_data = item.get("data") if isinstance(item.get("data"), dict) else {}
                                latest_data["text"] = t
                                break

            if not latest_data or "text" not in latest_data:
                # Попытка восстановить из Redis readings_history
                history = await get_readings_history(vk_id)
                found_item = None
                for item in reversed(history):
                    if item.get("section") == section:
                        found_item = item
                        break
                if found_item:
                    latest_data = found_item.get("data") or {}
                    if not isinstance(latest_data, dict):
                        latest_data = {}
                    if "text" not in latest_data and found_item.get("text"):
                        latest_data["text"] = found_item.get("text")
                    if not latest_data and found_item.get("text"):
                        latest_data = {"text": found_item.get("text")}

            if not latest_data or "text" not in latest_data:
                await bot.api.messages.send(
                    peer_id=peer_id,
                    message="🔮 Текст разбора недоступен. Сгенерируйте разбор заново в разделе Услуг.",
                    random_id=random.getrandbits(63),
                )
                return

            await bot.api.messages.send(
                peer_id=peer_id,
                message="Создаю PDF-файл, подожди секунду...",
                random_id=random.getrandbits(63),
            )
            # FIX (аудит 2026-11-10): запись в CWD ненадёжна (эфемерный FS, на Render
            # может быть read-only) - временные файлы только в системный temp
            pdf_name = os.path.join(tempfile.gettempdir(), f"report_{vk_id}_{section}.pdf")

            # Берем данные рождения из Redis, с надежным фолбэком на Supabase/VK
            from cache import get_temp_birth_data, set_temp_birth_data

            temp_birth = await get_temp_birth_data(vk_id) or {}
            if not temp_birth:
                if user.get("core_profile"):
                    cp = user.get("core_profile", "").strip()
                    parts = cp.split(maxsplit=2)
                    if len(parts) >= 3:
                        temp_birth = {
                            "date": parts[0],
                            "time": parts[1],
                            "city": parts[2],
                        }
                    elif len(parts) == 2:
                        temp_birth = {
                            "date": parts[0],
                            "time": "12:00",
                            "city": parts[1],
                        }
                    elif len(parts) == 1:
                        temp_birth = {"date": parts[0], "time": "12:00", "city": ""}

                if not temp_birth:
                    try:
                        users_info = await bot.api.users.get(
                            user_ids=[vk_id], fields=["bdate", "city"]
                        )
                        if users_info:
                            info = users_info[0]
                            bdate = info.bdate or ""
                            city = ""
                            if info.city and hasattr(info.city, "title"):
                                city = info.city.title
                            temp_birth = {"date": bdate, "time": "12:00", "city": city}
                    except Exception as e:
                        logger.error(f"Error fetching VK data as fallback for PDF: {e}")

                # Если все еще пусто, подставляем дефолтные метаданные без лишних вопросов к адепту
                if not temp_birth or not temp_birth.get("date"):
                    temp_birth = {"date": "Скрыто", "time": "12:00", "city": "Космос"}

                await set_temp_birth_data(vk_id, temp_birth)

            b_info = f"{temp_birth.get('date', '')} {temp_birth.get('time', '')} {temp_birth.get('city', '')}"
            u_name = user.get("first_name") or user.get("purchased_sections", {}).get(
                "first_name", "Адепт"
            )
            card_data = get_card_data(card_id) if card_id else {}
            current_date_str = datetime.datetime.now().strftime("%d.%m.%Y")

            from modules.utils.consts import SKIN_DISPLAY_NAMES

            active_skin = user.get("active_skin", "olesya")
            char_name = SKIN_DISPLAY_NAMES.get(active_skin, "Проводник")

            # Восстанавливаем временные файлы на диске для WeasyPrint, если они были удалены
            temp_files_to_clean = []
            if latest_data.get("sigil_photo"):
                full_sigil_path = latest_data.get("sigil_photo")
                if not os.path.exists(full_sigil_path):
                    wish = latest_data.get("sigil_wish") or "Удача и Изобилие"
                    from modules.tarot.secret_arts_logic import generate_sigil_image

                    # to_thread: синхронный Pillow замораживал весь event loop
                    success_sigil = await asyncio.to_thread(
                        generate_sigil_image, wish, full_sigil_path
                    )
                    if success_sigil:
                        temp_files_to_clean.append(full_sigil_path)
            elif latest_data.get("eye_photo"):
                full_eye_path = latest_data.get("eye_photo")
                if not os.path.exists(full_eye_path):
                    # FIX (аудит 2026-11-10): восстановление фото глаза вынесено в
                    # secret_arts_logic (URL из Redis + SSRF-гейт + to_thread)
                    from modules.tarot.secret_arts_logic import restore_eye_image

                    if await restore_eye_image(vk_id, full_eye_path, latest_data.get("eye_url")):
                        temp_files_to_clean.append(full_eye_path)

            section_display_name = (
                TAROT_SPREADS[section]["title"].upper()
                if section in TAROT_SPREADS
                else section.upper()
            )

            try:
                async with pdf_semaphore:
                    success = await asyncio.to_thread(
                        generate_premium_pdf,
                        user_name=u_name,
                        birth_info=b_info,
                        section_name=section_display_name,
                        text_content=latest_data.get("text", ""),
                        output_filename=pdf_name,
                        card_id=card_id,
                        advice_content="",
                        card_name=card_data.get("name"),
                        card_description=card_data.get("description"),
                        shadow_side=latest_data.get("shadow_side", ""),
                        activation_level=latest_data.get("activation_level")
                        if section not in ["palmistry", "dream"]
                        else None,
                        activation_comment=latest_data.get("activation_comment", ""),
                        affirmations=latest_data.get("affirmations", ""),
                        next_activation_date=latest_data.get(
                            "next_activation_date", ""
                        ),
                        thirty_day_forecast=latest_data.get("thirty_day_forecast", ""),
                        activation_recommendations=latest_data.get(
                            "activation_recommendations", ""
                        ),
                        star_code=latest_data.get("star_code", ""),
                        energy_map=latest_data.get("energy_map", ""),
                        current_date=current_date_str,
                        palm_photos=latest_data.get("palm_photos"),
                        interesting_facts=latest_data.get("interesting_facts", ""),
                        character_name=char_name,
                        sigil_photo=latest_data.get("sigil_photo"),
                        eye_photo=latest_data.get("eye_photo"),
                        section_key=section,
                        **{k: v for k, v in latest_data.items() if k not in [
                            "text", "shadow_side", "activation_level", "activation_comment",
                            "affirmations", "next_activation_date", "thirty_day_forecast",
                            "activation_recommendations", "star_code", "energy_map",
                            "palm_photos", "interesting_facts", "sigil_photo", "eye_photo"
                        ]}
                    )
                if success and os.path.exists(pdf_name):
                    doc = await upload_pdf_to_vk(
                        bot.api,
                        filepath=pdf_name,
                        title=f"{section}.pdf",
                        peer_id=peer_id,
                    )
                    if not doc:
                        await bot.api.messages.send(
                            peer_id=peer_id,
                            message="Ошибка при загрузке PDF в систему ВК. Попробуйте позже.",
                            random_id=random.getrandbits(63),
                        )
                        return

                    from modules.keyboards import post_pdf_kb

                    kb = post_pdf_kb(section, card=card_id)
                    await bot.api.messages.send(
                        peer_id=peer_id,
                        message="Твой PDF-файл готов. Ты можешь сохранить его или поделиться с друзьями:",
                        attachment=doc,
                        random_id=random.getrandbits(63),
                        keyboard=kb,
                    )
                else:
                    await bot.api.messages.send(
                        peer_id=peer_id,
                        message="Ошибка при создании PDF. Пожалуйста, попробуйте позже.",
                        random_id=random.getrandbits(63),
                    )
            finally:
                # Очищаем временные воссозданные файлы и сгенерированный PDF
                for tmp_f in temp_files_to_clean:
                    if os.path.exists(tmp_f):
                        try:
                            os.remove(tmp_f)
                        except Exception as e:
                            logger.error(
                                f"Error removing recreated temp file {tmp_f}: {e}"
                            )
                if os.path.exists(pdf_name):
                    try:
                        os.remove(pdf_name)
                    except Exception as e:
                        logger.error(
                            f"Error removing generated PDF file {pdf_name}: {e}"
                        )
        elif cmd == "profile_action":
            action, conv_id = payload.get("action"), obj.get("conversation_message_id")
            if action == "settings":
                await settings_handler(
                    vk_id=vk_id,
                    peer_id=peer_id,
                    skip_lock=True,
                    conversation_message_id=conv_id,
                )
            elif action == "advanced_settings":
                from modules.profile.handlers import show_advanced_settings

                await show_advanced_settings(
                    vk_id=vk_id,
                    peer_id=peer_id,
                    skip_lock=True,
                    conversation_message_id=conv_id,
                )
            elif action == "bind_email":
                await set_user_state(
                    vk_id,
                    json.dumps({"step": "waiting_email_input"}),
                )
                kb = Keyboard(inline=True)
                kb.add(
                    Callback(
                        "❌ Отмена",
                        payload={"cmd": "profile_action", "action": "back_to_profile"},
                    ),
                    color=KeyboardButtonColor.NEGATIVE,
                )
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=conv_id,
                    message="📧 Введи свой Email для привязки аккаунта и переноса прогресса в мобильное приложение АНТИ-ТАР:",
                    keyboard=kb.get_json(),
                )
            elif action == "bind_telegram":
                tg_username = os.getenv("TG_BOT_USERNAME", "").strip().lstrip("@")
                kb = Keyboard(inline=True)
                if tg_username:
                    from cache import create_link_token

                    token = await create_link_token(vk_id, ttl=600)
                    deep_link = f"https://t.me/{tg_username}?start=link_{token}"
                    kb.add(
                        OpenLink(deep_link, "🚀 Открыть Telegram-бота"),
                    )
                    kb.row()
                    msg_text = (
                        "📱 Привязка Telegram-аккаунта\n\n"
                        "Нажми кнопку ниже и запусти бота (кнопка Start). "
                        "Твой баланс энергии, скины и коллекция карт объединятся автоматически.\n\n"
                        f"⏳ Ссылка действует 10 минут:\n{deep_link}"
                    )
                else:
                    msg_text = "📱 Telegram-бот сейчас настраивается — совсем скоро здесь появится ссылка для привязки!"
                kb.add(
                    Callback(
                        "⬅️ Назад в профиль",
                        payload={"cmd": "profile_action", "action": "back_to_profile"},
                    ),
                    color=KeyboardButtonColor.SECONDARY,
                )
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=conv_id,
                    message=msg_text,
                    keyboard=kb.get_json(),
                )
            elif action == "change_data":
                await set_user_state(
                    vk_id,
                    json.dumps({"step": "waiting_birth_date", "conv_id": conv_id}),
                )
                kb = Keyboard(inline=True).add(
                    Callback(
                        "ОТМЕНА",
                        payload={"cmd": "profile_action", "action": "settings"},
                    ),
                    color=KeyboardButtonColor.NEGATIVE,
                )
                att = await upload_local_photo(
                    bot.api, "uslugi/settings.jpeg", peer_id=vk_id
                )
                await ghost_edit(
                    bot.api,
                    peer_id,
                    conversation_message_id=conv_id,
                    message="Для калибровки звездного пути напиши свою ДАТУ рождения (например, 15.04.1990). Данные будут храниться 24 часа для проведения ритуалов.",
                    keyboard=kb.get_json(),
                    attachment=att,
                )
            elif action == "change_skin":
                await settings_choose_character(
                    vk_id=vk_id, peer_id=peer_id, skip_lock=True, edit_msg_id=conv_id
                )
            elif action == "cancel_sub":
                user = await get_user(vk_id)
                purchased = user.get("purchased_sections", {})
                purchased["whisper_muted"] = True
                await update_user(vk_id, {"purchased_sections": purchased})
                from modules.keyboards import settings_menu_kb

                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=conv_id,
                    message="Шепот звезд успешно отключен. Ты больше не будешь получать ежедневные послания, но доступ к услугам подписки сохранен.",
                    keyboard=settings_menu_kb(vk_id, is_muted=True),
                )
            elif action == "resume_sub":
                user = await get_user(vk_id)
                purchased = user.get("purchased_sections", {})
                purchased["whisper_muted"] = False
                await update_user(vk_id, {"purchased_sections": purchased})
                from modules.keyboards import settings_menu_kb

                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=conv_id,
                    message="Шепот звезд снова активен! Завтра ты получишь новое послание.",
                    keyboard=settings_menu_kb(vk_id, is_muted=False),
                )
            elif action == "reset_account":
                await set_user_state(
                    vk_id, json.dumps({"step": "waiting_reset_confirm"})
                )
                kb = (
                    Keyboard(inline=True)
                    .add(
                        Callback(
                            "ПОДТВЕРДИТЬ СБРОС",
                            payload={
                                "cmd": "profile_action",
                                "action": "confirm_reset",
                            },
                        ),
                        color=KeyboardButtonColor.NEGATIVE,
                    )
                    .row()
                    .add(
                        Callback(
                            "Назад в профиль",
                            payload={
                                "cmd": "profile_action",
                                "action": "back_to_profile",
                            },
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                )
                att = await upload_local_photo(
                    bot.api, "uslugi/settings.jpeg", peer_id=vk_id
                )
                await ghost_edit(
                    bot.api,
                    peer_id,
                    conversation_message_id=conv_id,
                    message="⚠️ ВНИМАНИЕ: Это действие безвозвратно удалит все ваши данные, покупки и прогресс в системе. Вы уверены?",
                    keyboard=kb.get_json(),
                    attachment=att,
                )
            elif action == "confirm_reset":
                # Очищаем только историю и теги
                await update_user(
                    vk_id, {"readings_history": [], "tags": [], "core_profile": ""}
                )
                # Удаляем данные из Redis
                from cache import clear_all_pii

                await clear_all_pii(vk_id)
                await set_user_state(vk_id, "")
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=conv_id,
                    message="Твои личные данные и история полностью стерты. Твой путь чист, но сила звезд (баланс) осталась с тобой.",
                )
            elif action == "back_to_profile":
                from modules.profile.views import show_profile_logic

                await show_profile_logic(
                    vk_id=vk_id,
                    peer_id=peer_id,
                    skip_lock=True,
                    conversation_message_id=conv_id,
                )
            elif action == "guide":
                await show_guide_logic(
                    vk_id, peer_id, skip_lock=True, conversation_message_id=conv_id
                )
            elif action == "admin_console":
                from modules.utils import ADMIN_ID as _ADMIN_ID_GUARD3
                if vk_id != _ADMIN_ID_GUARD3:
                    return
                await show_admin_console(peer_id, conversation_message_id=conv_id)
            elif action == "syndicate":
                await syndicate_dashboard_logic(
                    vk_id=vk_id,
                    peer_id=peer_id,
                    skip_lock=True,
                    conversation_message_id=conv_id,
                )
            elif action == "grimoire":
                await show_grimoire_main(
                    vk_id, peer_id, skip_lock=True, conversation_message_id=conv_id
                )
            elif action == "tariffs":
                await show_tariffs(vk_id, peer_id, 0)
            elif action == "get_seal":
                from modules.profile.views import get_seal_logic

                await get_seal_logic(
                    vk_id=vk_id,
                    peer_id=peer_id,
                    skip_lock=True,
                    conversation_message_id=conv_id,
                )
            elif action == "enter_seal":
                await set_user_state(vk_id, "waiting_for_seal")
                kb = Keyboard(inline=True).add(
                    Callback(
                        "Отмена",
                        payload={"cmd": "profile_action", "action": "cancel_seal"},
                    ),
                    color=KeyboardButtonColor.NEGATIVE,
                )
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="Введи Теневой Шифр, который тебе передал другой адепт:",
                    keyboard=kb.get_json(),
                )
            elif action == "cancel_seal":
                await set_user_state(vk_id, "")
                await syndicate_dashboard_logic(
                    vk_id=vk_id, peer_id=peer_id, skip_lock=True
                )
        elif cmd == "hall_of_prophets":
            from modules.profile.settings import settings_choose_character_logic

            await settings_choose_character_logic(
                vk_id,
                peer_id,
                skip_lock=True,
                idx=0,
                edit_msg_id=obj.get("conversation_message_id"),
            )
        elif cmd == "skins_page":
            from modules.profile.settings import settings_choose_character_logic

            await settings_choose_character_logic(
                vk_id,
                peer_id,
                skip_lock=True,
                idx=payload.get("page", 0),
                edit_msg_id=obj.get("conversation_message_id"),
            )
        elif cmd == "skin_quest":
            # QA 2026-12: раньше здесь был голый return (обработан только
            # снакбаром выше) - кнопка «Как открыть» у квестовых скинов была
            # мертвой. Показываем текст квеста с текущим прогрессом.
            _quest_skin = payload.get("skin") or ""
            from modules.skins import get_dynamic_quest_text
            _quest_text = await get_dynamic_quest_text(vk_id, _quest_skin)
            await safe_edit(
                peer_id=peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                message=_quest_text or "Квест этого проводника пока недоступен.",
            )
        elif cmd == "share_click":
            return  # Уже обработано в начале
        elif cmd == "buy":
            buy_type, key = payload.get("type"), payload.get("key")
            prices = {
                "sex": 1000,
                "money": 900,
                "shadow": 700,
                "final": 1200,
                "synastry": 1500,
                "palmistry": 1200,
                "dream": 1000,
                "all": 3000,
                "oracle": 500,
                "antitaro": 500,
                "oracle_upsell": 250,
                "micro_insight": 100,
                "destiny_card": 1500,
                "destiny_card_update": 1000,
                "tariff_1": 990,
                "tariff_2": 2900,
                "tariff_vip": 5900,
                "topup_tripwire": 99,
                "topup_5000": 500,
                "topup_10000": 1000,
                "topup_50000": 3500,
                "oculomancy": 1200,
                "sigil": 1000,
                "karma": 900,
                "totem": 900,
                "astro_geo": 900,
                "egyptian_oracle": 700,
                "shadow_oracle": 700,
                "alchemist": 700,
                "chrono": 700,
                "charoslov": 600,
            }
            prices.update(TAROT_SPREAD_PRICES)
            amount_needed = prices.get(key)
            if not amount_needed:
                return

            # ПРОВЕРКА VIP-БЕЗЛИМИТА (не распространяется на каталог «Тайные искусства»)
            user = await get_user(vk_id)

            # ПРОВЕРКА ДАТЫ РОЖДЕНИЯ ПЕРЕД ПОКУПКОЙ УСЛУГ (кроме пополнений, тарифов и раскладов Таро)
            if (buy_type == "service" and key not in TAROT_SPREAD_KEYS) or key in ["destiny_card", "destiny_card_update"]:
                from cache import get_birth_data_or_fallback

                birth_data = await get_birth_data_or_fallback(vk_id, user)
                if not birth_data:
                    # Пытаемся спарсить из ВК
                    try:
                        users_info = await bot.api.users.get(
                            user_ids=[vk_id], fields=["bdate", "city"]
                        )
                        bdate, city = "", ""
                        if users_info:
                            info = users_info[0]
                            bdate = info.bdate or ""
                            if info.city and hasattr(info.city, "title"):
                                city = info.city.title

                        original_intent = {"cmd": "buy", "type": buy_type, "key": key}
                        conv_id = obj.get("conversation_message_id")

                        if bdate and city:
                            # Данные есть в ВК
                            state_dict = {
                                "step": "confirm_data",
                                "date": bdate,
                                "time": "12:00",
                                "city": city,
                                "conv_id": conv_id,
                                "original_intent": original_intent,
                            }
                            await set_user_state(peer_id, json.dumps(state_dict))
                            if peer_id != vk_id:
                                await set_user_state(vk_id, json.dumps(state_dict))

                            kb = Keyboard(inline=True)
                            kb.add(
                                Callback(
                                    "✅ ВЕРНО", payload={"cmd": "confirm_registration"}
                                ),
                                color=KeyboardButtonColor.POSITIVE,
                            )
                            kb.row().add(
                                Callback(
                                    "🔄 ИЗМЕНИТЬ",
                                    payload={"cmd": "edit_onboarding_data"},
                                ),
                                color=KeyboardButtonColor.NEGATIVE,
                            )

                            text = (
                                "🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\n"
                                "Чтобы я могла провести ритуал, пожалуйста, проверь верны ли твои данные:\n\n"
                                f"☾ Дата: {bdate}\n"
                                f"☾ Город: {city}\n"
                                "☾ Время: 12:00 (по умолчанию)\n\n"
                                "Всё верно?"
                            )
                            await safe_edit(
                                peer_id=peer_id,
                                conversation_message_id=conv_id,
                                message=text,
                                keyboard=kb.get_json(),
                            )
                            return
                        else:
                            # Данных в ВК нет или неполные
                            state_data = {
                                "step": "waiting_birth_date",
                                "conv_id": conv_id,
                                "original_intent": original_intent,
                            }
                            await set_user_state(peer_id, json.dumps(state_data))
                            if peer_id != vk_id:
                                await set_user_state(vk_id, json.dumps(state_data))
                            await safe_edit(
                                peer_id=peer_id,
                                conversation_message_id=conv_id,
                                message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nЧтобы я могла настроиться на твою энергию и провести ритуал, шепни мне дату своего рождения (например, 15.04.1990):",
                            )
                            return
                    except Exception as e:
                        logger.error(f"Error parsing VK data during buy: {e}")
                        # Fallback to manual
                        state_data = {
                            "step": "waiting_birth_date",
                            "conv_id": obj.get("conversation_message_id"),
                            "original_intent": {
                                "cmd": "buy",
                                "type": buy_type,
                                "key": key,
                            },
                        }
                        await set_user_state(vk_id, json.dumps(state_data))
                        await safe_edit(
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                            message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nЧтобы я могла настроиться на твою энергию и провести ритуал, шепни мне дату своего рождения (например, 15.04.1990):",
                        )
                        return

            user = await get_user(vk_id)
            if not user:
                return
            balance = int(user.get("balance", 0) or 0)

            # FIX (QA-аудит 2026-11): Карта Судьбы списывает энергию внутри
            # generate_destiny_card_logic. Раньше buy списывал ЕЩЕ раз -
            # двойное списание 1500/1000, а при нехватке - потеря денег без карты.
            if buy_type == "service" and key in ["destiny_card", "destiny_card_update"]:
                from modules.tarot.destiny import generate_destiny_card_logic

                await generate_destiny_card_logic(
                    vk_id,
                    peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    is_update=(key == "destiny_card_update"),
                )
                return

            # VIP-безлимит: Сонник и Хиромантия бесплатны по тарифу (обещание
            # из описания тарифа, QA-аудит) - направляем на ввод данных без списания
            if buy_type == "service" and key in ["palmistry", "dream"]:
                from modules.utils.logic import is_vip_unlimited

                if is_vip_unlimited(user):
                    if key == "palmistry":
                        await set_user_state(vk_id, json.dumps({"step": "waiting_palmistry_photos"}))
                        vip_msg = (
                            "💎 VIP-БЕЗЛИМИТ АКТИВЕН - РИТУАЛ БЕСПЛАТЕН\n\n"
                            "✨ ДЛЯ НОВОГО АНАЛИЗА ПРИШЛИ ДВЕ ФОТОГРАФИИ ЛАДОНЕЙ:\n\n"
                            "• Левая ладонь\n"
                            "• Правая ладонь\n\n"
                            "Убедись, что линии четко видны."
                        )
                    else:
                        await set_user_state(vk_id, json.dumps({"step": "waiting_dream_text"}))
                        vip_msg = (
                            "💎 VIP-БЕЗЛИМИТ АКТИВЕН - РИТУАЛ БЕСПЛАТЕН\n\n"
                            "Расскажи мне свой сон подробным текстом.\n\n"
                            "Можно добавить:\n"
                            "- Когда приснился (дата/время)\n"
                            "- Настроение после пробуждения\n"
                            "- Любые важные детали\n\n"
                            "Чем подробнее опишешь - тем точнее будет разбор."
                        )
                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message=vip_msg,
                    )
                    return

            # VIP-безлимит вне каталога тайных искусств и раскладов Таро (QA 2026-12):
            # use_section уже даёт VIP бесплатный доступ к этим разделам, каталог
            # через confirm_buy списывал полную цену - выравниваем. Расклады и
            # тайные искусства платны для всех, destiny обработана выше.
            if buy_type == "service" and key not in TAROT_SPREAD_KEYS:
                _secret_arts_keys_buy = {"oculomancy", "sigil", "alchemist", "karma", "totem", "astro_geo", "egyptian_oracle", "shadow_oracle", "chrono", "charoslov"}
                if key not in _secret_arts_keys_buy:
                    from modules.utils.logic import is_vip_unlimited as _is_vip_unlimited_buy
                    if _is_vip_unlimited_buy(user):
                        amount_needed = 0

            # Process dynamically calculated discounts via abandoned cart payload
            if buy_type in ["abandoned_10", "abandoned_15"]:
                amount_needed = int(
                    amount_needed * (0.90 if buy_type == "abandoned_10" else 0.85)
                )
                buy_type = (
                    "service"
                    if (
                        key
                        in [
                            "sex",
                            "money",
                            "shadow",
                            "final",
                            "synastry",
                            "all",
                            "oracle",
                            "antitaro",
                            "micro_insight",
                        ]
                        or key in TAROT_SPREAD_KEYS
                        or key
                        in [
                            "oculomancy",
                            "sigil",
                            "alchemist",
                            "karma",
                            "totem",
                            "astro_geo",
                            "egyptian_oracle",
                            "shadow_oracle",
                            "chrono",
                            "charoslov",
                            "palmistry",
                            "dream",
                        ]
                    )
                    else "tariff"
                    if key.startswith("tariff_")
                    else "topup"
                )

            # Для прямых пополнений сразу ведем на оплату
            if buy_type == "topup" or key.startswith("topup_"):
                rubles = amount_needed

                # Трекинг потраченных рублей
                p = user.get("purchased_sections", {})
                p["stats_total_rubles"] = p.get("stats_total_rubles", 0) + rubles
                await update_user(vk_id, {"purchased_sections": p})
                # Определяем количество энергии по ключу
                energy_map = {
                    "topup_tripwire": 1200,
                    "all": 3000,
                    "tariff_vip": 5900,
                    "topup_5000": 5000,
                    "topup_10000": 10000,
                    "topup_50000": 50000,
                }
                energy_amount = energy_map.get(key, rubles * 10)

                # Трекинг брошенной корзины
                p = user.get("purchased_sections", {})
                p["last_cart_item"] = key
                p["last_cart_stage"] = 0
                p["last_cart_at"] = datetime.datetime.now(
                    datetime.timezone.utc
                ).isoformat()
                await update_user(vk_id, {"purchased_sections": p})

                from modules.payments.yookassa import create_yookassa_payment

                # FIX (аудит 2026-11): обещанная энергия уезжает в metadata платежа -
                # вебхук начислит ровно ее (раньше energy_map игнорировался и
                # трипвайер 99 RUB давал 990 ✨ вместо обещанных 1200)
                payment_url = await create_yookassa_payment(
                    amount=rubles,
                    description=f"Пополнение баланса: {energy_amount} энергии",
                    user_id=vk_id,
                    energy_amount=energy_amount,
                )

                if payment_url:
                    kb = Keyboard(inline=True).add(
                        OpenLink(link=payment_url, label="💳 ОПЛАТИТЬ КАРТОЙ")
                    )
                    kb.row().add(
                        Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    await ghost_edit(
                        bot.api,
                        peer_id,
                        f"💳 ПОПОЛНЕНИЕ БАЛАНСА\n\nВы выбрали пакет: {energy_amount} ✨\nСтоимость: {rubles} RUB\n\nНажмите кнопку ниже для перехода к оплате.",
                        conversation_message_id=obj.get("conversation_message_id"),
                        keyboard=kb.get_json(),
                    )
                else:
                    await bot.api.messages.send(
                        peer_id=peer_id,
                        message="Ошибка при создании платежа. Попробуйте позже.",
                        random_id=random.getrandbits(63),
                    )
                return

            if balance >= amount_needed:
                # Атомарное списание вместо read-modify-write: гонка больше
                # не может обнулить параллельное пополнение (аудит 2026-11)
                from database import spend_user_balance

                # amount_needed == 0: VIP-безлимит, RPC spend с 0 вернёт BAD_AMOUNT
                if amount_needed > 0:
                    new_balance = await spend_user_balance(vk_id, amount_needed)
                else:
                    new_balance = balance
                if new_balance is None:
                    logger.warning(f"Race on spend for {vk_id} ({key}): funds gone mid-purchase")
                    # FIX (QA-аудит): раньше юзер получал тишину - теперь честное сообщение
                    await bot.api.messages.send(
                        peer_id=peer_id,
                        message="✦ Энергия ушла в другой поток. Баланс изменился - глянь его в профиле и попробуй снова.",
                        random_id=random.getrandbits(63),
                    )
                    return

                if key == "oracle_upsell":
                    key = "oracle"  # resolve the upsell back to its base service

                # FIX (аудит 2026-11-10): фиксируем факт оплаты в этом запуске.
                # handle_generation_failure вернёт энергию только при живом ключе -
                # раньше рефанд по прайсу начислялся при любом сбое, даже без оплаты
                # (фарм энергии через старые кнопки и провокацию сбоев)
                from cache import redis_client as _rc

                try:
                    # Значение paid_run = фактически уплаченная сумма (QA 2026-12):
                    # рефанд по цене секции давал 500 за oracle_upsell по факту 250
                    if amount_needed > 0:
                        await _rc.set(f"paid_run:{vk_id}:{key}", str(amount_needed), ex=600)
                except Exception as e:
                    # Аудит 2026-12: без paid_run сбой ИИ не даст рефанд - юзер
                    # платил за воздух. Возвращаем энергию сразу и останавливаем.
                    logger.warning(f"paid_run set failed for {vk_id}/{key}: {e}")
                    from database import add_energy
                    await add_energy(vk_id, amount_needed)
                    await bot.api.messages.send(
                        peer_id=peer_id,
                        message="✦ Связь с Матрицей оборвалась до начала - энергия возвращена на баланс. Попробуй еще раз через минуту.",
                        random_id=random.getrandbits(63),
                    )
                    return

                if buy_type == "skin":
                    await process_skin_action_logic(
                        vk_id,
                        peer_id,
                        skip_lock=True,
                        payload={"cmd": "set_skin", "skin": key},
                        conversation_message_id=obj.get("conversation_message_id"),
                    )
                    return

                if buy_type == "service":
                    from database import add_event

                    asyncio.create_task(
                        add_event(vk_id, "paid_feature_used", {"service": key})
                    )
                    if key in TAROT_SPREAD_KEYS:
                        from modules.tarot.spreads_logic import initiate_spread_flow

                        await initiate_spread_flow(
                            vk_id,
                            peer_id,
                            key,
                            edit_msg_id=obj.get("conversation_message_id"),
                        )
                    else:
                        await process_payment_and_generate(
                            vk_id,
                            key,
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                        )
                elif buy_type == "tariff":
                    # FIX (аудит 2026-11): key="all" из экрана тарифов - это
                    # вечный пакет "Полная Натальная Карта" (3000 ✨), а не
                    # подписка. Раньше юзер платил 3000 ✨ и получал лишь
                    # 30-дневный транзит без has_full_chart.
                    if key == "all":
                        await process_payment_and_generate(
                            vk_id,
                            "all",
                            peer_id=peer_id,
                            conversation_message_id=obj.get("conversation_message_id"),
                        )
                        return

                    days = 7 if key == "tariff_1" else 30
                    new_expires = datetime.datetime.now(
                        datetime.timezone.utc
                    ) + datetime.timedelta(days=days)
                    updates = {"transit_sub_expires_at": new_expires.isoformat()}
                    if key == "tariff_vip":
                        logger.warning(
                            f"USER {vk_id} PURCHASED VIP_ADEPT TARIFF (5900 energy) - UNLIMITED ACTIVATED"
                        )
                        p = user.get("purchased_sections", {})
                        for s in [
                            "sex",
                            "money",
                            "shadow",
                            "final",
                            "all",
                            "destiny_card_purchased",
                            "synastry",
                        ]:
                            p[s] = True
                        updates["purchased_sections"], updates["has_full_chart"] = (
                            p,
                            True,
                        )
                        # Безлимит на 30 дней
                        vip_expires = datetime.datetime.now(
                            datetime.timezone.utc
                        ) + datetime.timedelta(days=30)
                        updates["vip_unlimited_expires_at"] = vip_expires.isoformat()
                    await update_user(vk_id, updates)

                    from modules.skins import unlock_skin

                    await unlock_skin(bot.api, vk_id, "saint_germain")

                    tariff_names = {
                        "tariff_1": "Спутник (7 дней)",
                        "tariff_2": "Оракул (30 дней)",
                        "tariff_vip": "VIP-Адепт (30 дней)",
                    }
                    tariff_name = tariff_names.get(key, "Транзит")

                    text = (
                        f"🛰 ТАРИФ УСПЕШНО АКТИВИРОВАН\n\n"
                        f"Ты успешно подключил тариф: {tariff_name}.\n"
                        f"Твой транзит активен до {new_expires.strftime('%d.%m.%Y %H:%M')} UTC.\n"
                        f"Твой новый баланс: {new_balance} ✨\n\n"
                        "Теперь тебе доступен ежедневный Шепот Звезд — твой персональный навигатор матрицы. Каждое утро ты будешь получать личный прогноз и советы от Проводника."
                    )

                    if key == "tariff_vip":
                        text += "\n\n👑 Полный безлимит на Сонник и Хиромантию, а также вечный доступ к натальной карте успешно разблокированы!"

                    kb = Keyboard(inline=True)
                    kb.add(
                        Callback("🏠 В ГЛАВНОЕ МЕНЮ", payload={"cmd": "main_menu"}),
                        color=KeyboardButtonColor.PRIMARY,
                    )

                    await ghost_edit(
                        bot.api,
                        peer_id,
                        message=text,
                        conversation_message_id=obj.get("conversation_message_id"),
                        keyboard=kb.get_json(),
                    )
            else:
                diff_rubles = math.ceil((amount_needed - balance) / 10)
                from modules.payments.yookassa import create_yookassa_payment

                payment_url = await create_yookassa_payment(
                    amount=diff_rubles,
                    description=f"Разблокировка расклада {key}",
                    user_id=vk_id,
                )

                free_teaser_used = user.get("free_teaser_used", False) if user else False

                if not free_teaser_used and buy_type == "service":
                    # Механика платного тизера Hook & Pay (генерация 20% тизера)
                    from cache import get_temp_birth_data, get_core_profile
                    birth_data = await get_temp_birth_data(vk_id) or {}
                    core_profile = await get_core_profile(vk_id) or ""
                    u_name = user.get("first_name", "") if user else ""

                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message="✨ ВХОЖУ В ПОТОК МАТРИЦЫ ДЛЯ ФОРМИРОВАНИЯ ТИЗЕРА...",
                    )

                    try:
                        from ai_service import generate_section
                        # FIX (аудит 2026-11-10): sex_val хранится в purchased_sections
                        # (user.get("sex") не существует - тизер всегда был без гендера);
                        # purchased_skins обязателен - без него премиум-скины ловили ложный
                        # "Security Alert" и тизер деградировал в голос Олеси
                        _u_p = (user.get("purchased_sections", {}) or {}) if user else {}
                        res_data = await generate_section(
                            key,
                            birth_data.get("date"),
                            birth_data.get("time"),
                            birth_data.get("city"),
                            core_profile,
                            u_name,
                            _u_p.get("sex_val", 0),
                            skin=user.get("active_skin", "olesya") if user else "olesya",
                            purchased_skins=user.get("purchased_skins", ["olesya"]) if user else ["olesya"],
                            return_json=True
                        )
                        from modules.payments.logic import synthesize_chat_text
                        full_text = synthesize_chat_text(res_data, key) if isinstance(res_data, dict) else res_data
                    except Exception as e:
                        logger.error(f"Error generating teaser text: {e}")
                        full_text = None

                    if full_text and full_text != "ERROR_RPM_LIMIT":
                        # Помечаем сохраненный текст как НЕОПЛАЧЕННЫЙ тизер:
                        # иначе бесплатный gen_pdf отдавал полный платный разбор
                        # по старой кнопке (аудит 2026-11). В Redis кладем shortfall,
                        # чтобы вебхук ЮKassa вычел его из начисления при оплате.
                        await update_user(vk_id, {
                            "latest_reading_text": full_text,
                            "free_teaser_used": True,
                            "latest_reading_data": {"is_teaser": True, "key": key},
                        })
                        from cache import set_pending_teaser
                        await set_pending_teaser(vk_id, {
                            "key": key,
                            "shortfall": amount_needed - balance,
                            "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        })
                        from modules.utils.logic import extract_20_percent_teaser
                        teaser_part = extract_20_percent_teaser(full_text)

                        kb = Keyboard(inline=True)
                        if payment_url:
                            kb.add(OpenLink(link=payment_url, label="💳 ПОПОЛНИТЬ И ОТКРЫТЬ 100%")).row()
                        kb.add(
                            Callback("🎁 ПОЗВАТЬ ДРУГА (+500 ✨)", payload={"cmd": "get_referral"}),
                            color=KeyboardButtonColor.POSITIVE,
                        ).row()
                        kb.add(OpenLink(link="https://vk.com/@taroanti-oferta", label="📜 ПУБЛИЧНАЯ ОФЕРТА"))

                        teaser_msg = (
                            f"✨ [БЕСПЛАТНЫЙ ТИЗЕР: 20%] ✨\n\n"
                            f"{teaser_part}\n\n"
                            "───────────────────────\n"
                            "🔒 Дальнейший сакральный анализ скрыт за завесой матрицы...\n"
                            "Это лишь 20% твоего полного разбора от ИИ.\n\n"
                            f"Пополни баланс на {diff_rubles} RUB ({amount_needed - balance} ✨), чтобы мгновенно получить 100% текста!"
                        )

                        await ghost_edit(
                            bot.api,
                            peer_id=peer_id,
                            message=teaser_msg,
                            conversation_message_id=obj.get("conversation_message_id"),
                            keyboard=kb.get_json(),
                        )
                        return

                # Обычный экран недостатка энергии (если тизер уже использован)
                kb = Keyboard(inline=True)
                if payment_url:
                    kb.add(OpenLink(link=payment_url, label="💳 ОПЛАТИТЬ ЮKASSA")).row()

                kb.add(
                    Callback(
                        "🎁 ПОЗВАТЬ ДРУГА (+500 ✨)", payload={"cmd": "get_referral"}
                    ),
                    color=KeyboardButtonColor.POSITIVE,
                ).row()
                kb.add(
                    OpenLink(
                        link="https://vk.com/@taroanti-oferta",
                        label="📜 ПУБЛИЧНАЯ ОФЕРТА",
                    )
                )
                await ghost_edit(
                    bot.api,
                    peer_id=peer_id,
                    message=f"🛑 НЕДОСТАТОЧНО ЭНЕРГИИ.\nТвой баланс: {balance} ✨. Требуется: {amount_needed} ✨.\nСистема не может вскрыть этот слой матрицы.\n\nОплати недостающие {amount_needed - balance} энергии за {diff_rubles} RUB или позови друга, чтобы получить 500 ✨ бесплатно.\n\nСовершая оплату, вы принимаете условия публичной оферты: https://vk.com/@taroanti-oferta",
                    conversation_message_id=obj.get("conversation_message_id"),
                    keyboard=kb.get_json(),
                )
        elif cmd == "get_referral":
            from modules.profile.views import get_seal_logic

            await get_seal_logic(
                vk_id=vk_id,
                peer_id=peer_id,
                skip_lock=True,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd in ["grimoire_page", "grimoire_cards_list"]:
            await show_grimoire_page(
                vk_id,
                peer_id,
                payload.get("page", 0),
                skip_lock=True,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "dream_interpret_start":
            user = await get_user(vk_id)
            if user:
                purchased = user.get("purchased_sections", {})
                if purchased.get("dream"):
                    await set_user_state(
                        vk_id, json.dumps({"step": "waiting_dream_text"})
                    )
                    from modules.states import MyStates

                    await bot.state_dispenser.set(
                        peer_id,
                        MyStates.WAITING_DREAM_TEXT,
                        raw_json=json.dumps({"step": "waiting_dream_text"}),
                    )
                    msg = (
                        "Расскажи мне свой сон подробным текстом.\n\n"
                        "Можно добавить:\n"
                        "- Когда приснился (дата/время)\n"
                        "- Настроение после пробуждения\n"
                        "- Любые важные детали\n\n"
                        "Чем подробнее опишешь - тем точнее будет разбор."
                    )
                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message=msg,
                    )
                else:
                    await show_services(
                        vk_id,
                        peer_id,
                        0,
                        edit_msg_id=obj.get("conversation_message_id"),
                        is_catalog=True,
                        target_key="dream",
                    )

        elif cmd == "view_card":
            await view_card_direct(
                vk_id,
                peer_id,
                str(payload.get("id")),
                skip_lock=True,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "support":
            from modules.support import support_handler_logic

            await support_handler_logic(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "admin_reply_start":
            from modules.support import admin_reply_start_logic

            await admin_reply_start_logic(vk_id, payload.get("user_id"))
        elif cmd == "balance":
            await show_tariffs(
                vk_id, peer_id, 0, edit_msg_id=obj.get("conversation_message_id")
            )
        elif cmd == "show_rating":
            section, card = payload.get("section"), payload.get("card")
            await bot.api.messages.send(
                peer_id=peer_id,
                message="Оцени, насколько точно Оракул считал твое поле:",
                keyboard=rating_keyboard(section, card),
                random_id=random.getrandbits(63),
            )
        elif cmd == "back_to_forecast":
            await delete_bot_message(
                bot.api, peer_id, cmid=obj.get("conversation_message_id")
            )
        elif cmd == "set_rating":
            val, section = payload.get("val"), payload.get("section")
            await set_user_state(
                vk_id,
                json.dumps(
                    {
                        "step": "waiting_feedback_comment",
                        "rating": val,
                        "section": section,
                    }
                ),
            )
            await safe_edit(
                peer_id=peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                message="Матрица зафиксировала твою оценку. Оставь свой честный комментарий к прогнозу или можешь пропустить этот шаг, нажав кнопку ниже.",
                keyboard=feedback_skip_keyboard(),
            )
        elif cmd == "skip_feedback":
            state = await get_fsm_step(vk_id)
            if state and state.get("step") == "waiting_feedback_comment":
                rating, section = state.get("rating"), state.get("section")
                await save_feedback(vk_id, section, rating, comment="Пропущено")

                # Отправка в чат ВК
                from modules.support import send_feedback_to_chat

                await send_feedback_to_chat(vk_id, section, rating, "Пропущено")

                await set_user_state(vk_id, "")

                kb = Keyboard(inline=True)
                kb.add(
                    Callback("🔮 Новый расклад", payload={"cmd": "services_menu"}),
                    color=KeyboardButtonColor.POSITIVE,
                )
                kb.row()
                kb.add(
                    Callback("🏠 Главное меню", payload={"cmd": "main_menu"}),
                    color=KeyboardButtonColor.SECONDARY,
                )

                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="Спасибо за обратную связь! Твой вклад помогает системе эволюционировать.",
                    keyboard=kb.get_json(),
                )
        elif cmd == "destiny_card_info":
            from modules.tarot.destiny import destiny_card_info_logic

            await destiny_card_info_logic(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "buy_destiny_card":
            from modules.tarot.destiny import generate_destiny_card_logic

            await generate_destiny_card_logic(
                vk_id,
                peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
            )
        elif cmd == "confirm_buy":
            buy_type, key = payload.get("type"), payload.get("key")
            prices = {
                "sex": 1000,
                "money": 900,
                "shadow": 700,
                "final": 1200,
                "synastry": 1500,
                "palmistry": 1200,
                "dream": 1000,
                "all": 3000,
                "oracle": 500,
                "antitaro": 500,
                "oracle_upsell": 250,
                "micro_insight": 100,
                "destiny_card": 1500,
                "destiny_card_update": 1000,
                "skin": 1500,
                "tariff_1": 990,
                "tariff_2": 2900,
                "tariff_vip": 5900,
                "oculomancy": 1200,
                "sigil": 1000,
                "karma": 900,
                "totem": 900,
                "astro_geo": 900,
                "egyptian_oracle": 700,
                "shadow_oracle": 700,
                "alchemist": 700,
                "chrono": 700,
                "charoslov": 600,
            }
            prices.update(TAROT_SPREAD_PRICES)
            cost = prices.get(key, 0)

            user = await get_user(vk_id)

            # QA 2026-12: неизвестный ключ раньше трактовался как «VIP бесплатно»
            # и умирал молча в buy. Честная заглушка вместо фантомного подтверждения.
            if key not in prices:
                _kb = Keyboard(inline=True).add(
                    Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                    color=KeyboardButtonColor.SECONDARY,
                )
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="⚠️ Эта услуга временно недоступна. Выбери другую в меню.",
                    keyboard=_kb.get_json(),
                )
                return

            # VIP-безлимит вне каталога тайных искусств (как в use_section):
            # каталог и расклады Таро платны для всех, остальное по тарифу бесплатно
            _secret_arts_keys = {"oculomancy", "sigil", "alchemist", "karma", "totem", "astro_geo", "egyptian_oracle", "shadow_oracle", "chrono", "charoslov"}
            if buy_type == "service" and key not in _secret_arts_keys and key not in TAROT_SPREAD_PRICES:
                from modules.utils.logic import is_vip_unlimited as _is_vip_unlimited_confirm
                if _is_vip_unlimited_confirm(user):
                    cost = 0

            from modules.keyboards import confirmation_kb

            kb = confirmation_kb({"cmd": "buy", "type": buy_type, "key": key}, cost)
            confirm_msg = f"❓ ПОДТВЕРЖДЕНИЕ ПОКУПКИ\n\nВы уверены, что хотите приобрести эту услугу?\nБудет списано: {cost} ✨"
            if cost == 0:
                confirm_msg = "❓ ПОДТВЕРЖДЕНИЕ\n\nУ вас активен VIP-безлимит. Использовать услугу бесплатно?"

            await safe_edit(
                peer_id=peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                message=confirm_msg,
                keyboard=kb,
            )
        elif cmd == "show_offer":
            offer_url = "https://vk.com/@taroanti-oferta"
            await bot.api.messages.send(
                peer_id=peer_id,
                message=f"📜 ПУБЛИЧНАЯ ОФЕРТА:\n{offer_url}",
                random_id=random.getrandbits(63),
            )
        elif cmd == "skip_birth_time":
            state_dict = await get_fsm_step(vk_id)
            if not state_dict or state_dict.get("step") != "waiting_birth_time":
                state_dict = {"step": "waiting_birth_time", "date": "12.12.2000"}
            state_dict.update({"step": "waiting_birth_city", "time": "12:00"})
            await set_user_state(vk_id, json.dumps(state_dict))
            await safe_edit(
                peer_id=peer_id,
                conversation_message_id=obj.get("conversation_message_id"),
                message="🕯 Время скрыто, но это не помешает нам. И последний штрих — в каком ГОРОДЕ ты увидел свой первый звездный свет?",
            )
        elif cmd == "oracle_cut":
            # Анти-replay (аудит 2026-11-10): кнопка валидна только при активной
            # сессии (step=oracle_cut после ввода вопроса). Раньше старая кнопка
            # из истории фабриковала новую сессию с выдуманным вопросом
            # "Что меня ждет?" и пересоздавала расклад бесплатно
            state = await get_fsm_step(vk_id)
            if not state or state.get("step") != "oracle_cut" or not state.get("question"):
                await safe_edit(
                    peer_id=peer_id,
                    conversation_message_id=obj.get("conversation_message_id"),
                    message="🔮 Сессия Оракула завершена. Активируй Оракула заново через Каталог услуг.",
                    keyboard=Keyboard(inline=True).add(
                        Callback("🔮 ВСЕ УСЛУГИ", payload={"cmd": "services_menu"}),
                        color=KeyboardButtonColor.PRIMARY,
                    ).get_json(),
                )
                return
            question = state.get("question", "")
            pool = list(range(0, 78))
            random.shuffle(pool)
            pool = pool[:10]
            await set_user_state(
                vk_id,
                json.dumps(
                    {
                        "step": "oracle_draw",
                        "question": question,
                        "drawn_cards": [],
                        "pool": pool,
                    }
                ),
            )
            kb = Keyboard(inline=True)
            for _i, cid in enumerate(pool):
                kb.add(Callback("🎴", payload={"oracle_card": cid}))
                if (_i + 1) % 2 == 0 and (_i + 1) < len(pool):
                    kb.row()
            await safe_edit(
                peer_id=peer_id,
                message="✨ ШАГ 3 ИЗ 3: ТВОЙ ВЫБОР ✨\nПрислушайся к интуиции и выбери 3 карты, которые откликаются тебе сейчас.",
                conversation_message_id=obj.get("conversation_message_id"),
                keyboard=kb.get_json(),
            )
        elif cmd == "spread_cut":
            spread_key = payload.get("key")
            from modules.tarot.spreads_logic import handle_spread_cut

            await handle_spread_cut(
                vk_id,
                peer_id,
                spread_key,
                edit_msg_id=obj.get("conversation_message_id"),
            )
        elif cmd == "global_cut":
            target = payload.get("target")
            if target:
                # FIX (QA-аудит 2026-11): сохраняем данные партнера Синастрии
                # через переход - раньше имя и дата партнера стирались и юзер
                # платил 1500 за разбор с пустыми полями партнера
                _prev_state = (await get_fsm_step(vk_id)) or {}
                # QA 2026-12: crafted/старая кнопка не должна перезаписывать
                # активный чужой FSM любым target. Легитимные сеттеры перед
                # кнопкой ставят step=global_cut с тем же target_section.
                _prev_step = _prev_state.get("step", "") if isinstance(_prev_state, dict) else ""
                _prev_target = _prev_state.get("target_section") if isinstance(_prev_state, dict) else None
                if _prev_step != "global_cut" and _prev_target != target:
                    logger.warning(f"global_cut denied for vk_id={vk_id}: prev_step={_prev_step!r} target={target!r}")
                    await safe_edit(
                        peer_id=peer_id,
                        conversation_message_id=obj.get("conversation_message_id"),
                        message="🔒 Колода сдвигается после выбора услуги. Открой услугу в Каталоге.",
                    )
                    return
                await set_user_state(
                    vk_id,
                    json.dumps(
                        {
                            "step": "global_cut",
                            "target_section": target,
                            "partner_name": _prev_state.get("partner_name", ""),
                            "partner_date": _prev_state.get("partner_date", ""),
                        }
                    ),
                )
            else:
                state_dict = await get_fsm_step(vk_id)
                if state_dict:
                    target = state_dict.get("target_section")

            kb = Keyboard(inline=True)
            # 2x5 grid to fit within 6 rows limit
            for _i in range(10):
                kb.add(
                    Callback("🎴", payload={"cmd": "global_draw", "target": target}),
                    color=KeyboardButtonColor.SECONDARY,
                )
                if (_i + 1) % 2 == 0 and _i < 9:
                    kb.row()
            await safe_edit(
                peer_id=peer_id,
                message="Выбери карту из разложенных:",
                conversation_message_id=obj.get("conversation_message_id"),
                keyboard=kb.get_json(),
            )
        elif cmd == "global_draw":
            # 1. Сразу убираем кнопки и показываем статус
            conv_id = obj.get("conversation_message_id")
            await safe_edit(
                peer_id=peer_id,
                conversation_message_id=conv_id,
                message="✦ КАРТА ВЫБРАНА. ИНИЦИАЦИЯ...",
                keyboard=Keyboard(inline=True).get_json(),
            )

            target_section = payload.get("target")
            p_name = ""
            p_date = ""

            state_dict = await get_fsm_step(vk_id)
            if state_dict:
                if not target_section:
                    target_section = state_dict.get("target_section")
                p_name = state_dict.get("partner_name", "")
                p_date = state_dict.get("partner_date", "")

            if not target_section:
                logger.warning(f"Target section missing in global_draw for vk_id={vk_id}, defaulting to card_of_day")
                target_section = "card_of_day"

            await set_user_state(vk_id, "")

            card_id = str(random.randint(0, 77))
            card_data = get_card_data(card_id)
            user = await get_user(vk_id)

            if user:
                unlocked = user.get("unlocked_cards")
                if not isinstance(unlocked, dict):
                    unlocked = (
                        {str(c): "Первое касание" for c in unlocked}
                        if isinstance(unlocked, list)
                        else {}
                    )
                if card_id not in unlocked:
                    unlocked[card_id] = (
                        f"{card_data.get('name', 'Карта')} - {card_data.get('subtitle', 'Новое знание')}"
                    )
                await update_user(
                    vk_id,
                    {
                        "total_cards_received": user.get("total_cards_received", 0) + 1,
                        "unlocked_cards": unlocked,
                    },
                )

            # 2. Подготовка ассетов
            active_skin = user.get("active_skin", "olesya") if user else "olesya"
            skin_att = await upload_local_photo(
                bot.api, SKIN_ASSETS.get(active_skin, "o.png"), peer_id=vk_id
            )
            card_att = await upload_local_photo(
                bot.api, f"{card_id}.jpeg", peer_id=vk_id
            )

            atts = []
            if skin_att:
                atts.append(skin_att)
            if card_att:
                atts.append(card_att)

            from modules.utils.consts import SKIN_DISPLAY_NAMES

            p_display = SKIN_DISPLAY_NAMES.get(active_skin, "Проводник")

            # 3. Обновляем ТЕКУЩЕЕ сообщение, добавляя информацию о карте и картинки
            ritual_text = (
                f"🔮 Проводник: {p_display}\n"
                f"🃏 Твоя карта: {card_data.get('name')} — {card_data.get('subtitle')}\n"
                f"📖 Значение: {card_data.get('description')}\n\n"
                "------------------\n"
                "✦ СЧИТЫВАЮ ПОТОК ДЛЯ ПЕРСОНАЛИЗИРОВАННОГО РАЗБОРА..."
            )

            await safe_edit(
                peer_id=peer_id,
                conversation_message_id=conv_id,
                message=ritual_text,
                attachment=",".join(atts) if atts else None,
            )

            # 4. Запускаем генерацию. ВАЖНО: не передаем conversation_message_id,
            # чтобы результат пришел НОВЫМ сообщением и не стер карту.
            if target_section:
                asyncio.create_task(
                    execute_generation(
                        vk_id,
                        peer_id,
                        target_section,
                        p_name,
                        p_date,
                        card_id,
                        card_data,
                    )
                )
        elif "oracle_card" in payload:
            card_id, state_dict = payload["oracle_card"], await get_fsm_step(vk_id)
            if not state_dict or state_dict.get("step") != "oracle_draw":
                # Анти-replay (аудит 2026-11): раньше состояние расклада
                # фабриковалось заново - старые кнопки 🎴 давали бесконечные
                # бесплатные расклады. Теперь требуем активный сеанс.
                await safe_edit(
                    peer_id=peer_id,
                    message="Колода рассыпалась - время этого расклада истекло. Начни заново через Оракула в меню.",
                    conversation_message_id=obj.get("conversation_message_id"),
                )
                return
            drawn, pool = state_dict.get("drawn_cards", []), state_dict.get("pool", [])
            if card_id not in drawn:
                drawn.append(card_id)
            if len(drawn) < 3:
                state_dict["drawn_cards"] = drawn
                await set_user_state(vk_id, json.dumps(state_dict))

                # Фильтруем оставшиеся карты
                remaining = [c for c in pool if c not in drawn]

                kb, b_cnt = Keyboard(inline=True), 0
                for c_id in remaining:
                    kb.add(Callback("🎴", payload={"oracle_card": c_id}))
                    b_cnt += 1
                    if b_cnt % 2 == 0 and b_cnt < len(remaining):
                        kb.row()
                await safe_edit(
                    peer_id=peer_id,
                    message=f"Выбрано: {len(drawn)}/3...",
                    conversation_message_id=obj.get("conversation_message_id"),
                    keyboard=kb.get_json(),
                )
            else:
                await set_user_state(vk_id, "")
                conv_id = obj.get("conversation_message_id")
                await safe_edit(
                    peer_id=peer_id,
                    message="Выбрано: 3/3. Карты собраны.",
                    conversation_message_id=conv_id,
                    keyboard=Keyboard(inline=True).get_json(),
                )
                asyncio.create_task(
                    process_oracle_final(
                        vk_id,
                        state_dict.get("question", ""),
                        drawn,
                        conversation_message_id=conv_id,
                    )
                )
        elif "spread_card" in payload:
            card_id = payload.get("spread_card")
            spread_key = payload.get("key")
            from modules.tarot.spreads_logic import handle_spread_card_draw

            await handle_spread_card_draw(
                vk_id,
                peer_id,
                card_id,
                spread_key,
                edit_msg_id=obj.get("conversation_message_id"),
            )
    finally:
        await release_lock(vk_id)
