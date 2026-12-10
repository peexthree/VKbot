import random
import datetime
import json
from loguru import logger
from vkbottle import Keyboard, KeyboardButtonColor, Callback
from database import get_user, update_user, set_user_state
from modules.bot_init import bot
from modules.utils import (
    upload_local_photo, ghost_edit,
    start_dynamic_typing, stop_dynamic_typing
)
from modules.utils.logic import calculate_destiny_card

async def destiny_card_info_logic(vk_id: int, peer_id: int, conversation_message_id: int = None):
    """Информация о Карте Судьбы или вывод купленной"""
    user = await get_user(vk_id)
    if not user: return

    purchased = user.get("purchased_sections", {})
    from cache import get_destiny_card_data
    destiny_data = await get_destiny_card_data(vk_id)

    if purchased.get("destiny_card_purchased") and destiny_data:
        # ВЫВОД КУПЛЕННОЙ КАРТЫ
        from cards_data import get_card_data
        card_id = destiny_data.get("card_id", "0")
        card_data = get_card_data(card_id)
        res_text = destiny_data.get("text", "")

        # Добавляем кнопку обновления в клавиатуру
        kb = Keyboard(inline=True)
        kb.add(Callback("📜 ПОЛНЫЙ PDF-ОТЧЕТ", payload={"cmd": "gen_pdf", "section": "destiny_card", "card": card_id}), color=KeyboardButtonColor.POSITIVE)
        kb.row()
        kb.add(Callback("⭐️ Оценить прогноз", payload={"cmd": "show_rating", "section": "destiny_card", "card": card_id}), color=KeyboardButtonColor.PRIMARY)
        kb.row()
        kb.add(Callback("🔄 ОБНОВИТЬ (1000 ✨)", payload={"cmd": "confirm_buy", "type": "service", "key": "destiny_card_update"}), color=KeyboardButtonColor.PRIMARY)
        kb.row()
        kb.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)
        kb_json = kb.get_json()

        header = f"⭐ ТВОЯ КАРТА СУДЬБЫ: {card_data.get('name')} ⭐\n------------------\n\n"
        att = await upload_local_photo(bot.api, f"{card_id}.jpeg", peer_id=vk_id)

        await ghost_edit(
            bot.api,
            peer_id,
            header + res_text,
            conversation_message_id=conversation_message_id,
            attachment=att,
            keyboard=kb_json
        )
        return

    # ЭКРАН ПОКУПКИ
    text = (
        "⭐ ТВОЯ КАРТА СУДЬБЫ (DESTINY CARD) ⭐\n\n"
        "Это не просто ежедневный расклад. Это твой сакральный код, рассчитанный по дате твоего рождения.\n\n"
        "ЧТО ТЫ УЗНАЕШЬ:\n"
        "✅ Твой главный жизненный путь и предназначение.\n"
        "✅ Кармические задачи и уроки души.\n"
        "✅ Твои скрытые сильные и слабые стороны.\n"
        "✅ Пожизненные рекомендации и аффирмации.\n"
        "✅ ИНТЕРЕСНЫЕ ФАКТЫ о твоем воплощении.\n\n"
        "Генерируется один раз и доступна в профиле навсегда.\n\n"
        "Стоимость активации: 1500 ✨"
    )

    from modules.keyboards import confirmation_kb
    kb_buy = confirmation_kb({"cmd": "buy_destiny_card"}, 1500)

    att = await upload_local_photo(bot.api, "uslugi/WAYLIFE.jpeg", peer_id=vk_id)

    await ghost_edit(
        bot.api,
        peer_id,
        text,
        conversation_message_id=conversation_message_id,
        attachment=att,
        keyboard=kb_buy
    )

async def generate_destiny_card_logic(vk_id: int, peer_id: int, conversation_message_id: int = None, is_update: bool = False):
    """Генерация Карты Судьбы"""
    user = await get_user(vk_id)
    if not user: return

    # QA 2026-12: карта уже куплена (флаг destiny_card_purchased, а не
    # destiny_card) - повторный запуск через каталог/старую кнопку не должен
    # списывать 1500 повторно, показываем имеющуюся карту
    _existing_purchased = user.get("purchased_sections", {}) or {}
    if not is_update and _existing_purchased.get("destiny_card_purchased"):
        await destiny_card_info_logic(vk_id, peer_id, conversation_message_id)
        return

    balance = int(user.get("balance", 0) or 0)

    # Списываем энергию
    cost = 1000 if is_update else 1500
    from cache import get_destiny_card_data
    if is_update and not await get_destiny_card_data(vk_id):
        await bot.api.messages.send(peer_id=peer_id, message="🛑 Твои данные Карты Судьбы стерты из соображений безопасности. Пожалуйста, активируй карту заново.", random_id=random.getrandbits(63))
        return

    if balance < cost:
        from modules.services import show_tariffs
        await bot.api.messages.send(peer_id=peer_id, message=f"❌ Недостаточно энергии для {'обновления' if is_update else 'активации'} Карты Судьбы.", random_id=random.getrandbits(63))
        await show_tariffs(vk_id, peer_id)
        return

    purchased = user.get("purchased_sections", {})
    if not is_update:
        purchased["destiny_card_purchased"] = True

    # Атомарное списание вместо read-modify-write (аудит 2026-11):
    # refund старым снимком баланса затирал параллельные пополнения
    from database import spend_user_balance

    new_balance = await spend_user_balance(vk_id, cost)
    if new_balance is None:
        await bot.api.messages.send(peer_id=peer_id, message=f"❌ Недостаточно энергии для {'обновления' if is_update else 'активации'} Карты Судьбы.", random_id=random.getrandbits(63))
        return
    await update_user(vk_id, {"purchased_sections": purchased})

    await start_dynamic_typing(bot.api, peer_id, conversation_message_id=conversation_message_id)

    # FIX (аудит 2026-11-10): флаг "refund уже выполнен" - внешний except мог
    # вернуть энергию повторно после refund в промежуточной ветке или после
    # успешной выдачи карты (падение ghost_edit в финале)
    refunded = False

    async def _refund_once():
        nonlocal refunded
        if refunded:
            return
        refunded = True
        p_sec = user.get("purchased_sections", {}) or {}
        if not is_update:
            p_sec.pop("destiny_card_purchased", None)
        from database.users import add_energy

        await add_energy(vk_id, cost)
        await update_user(vk_id, {"purchased_sections": p_sec})

    try:
        from cache import get_temp_birth_data
        birth_data = await get_temp_birth_data(vk_id)
        if not birth_data:
            await stop_dynamic_typing(peer_id)
            await _refund_once()

            # Пытаемся спарсить из ВК
            try:
                users_info = await bot.api.users.get(user_ids=[vk_id], fields=["bdate", "city"])
                bdate, city = "", ""
                if users_info:
                    info = users_info[0]
                    bdate = info.bdate or ""
                    if info.city and hasattr(info.city, "title"): city = info.city.title

                if bdate and city:
                    # Данные есть в ВК, предлагаем подтвердить
                    state_dict = {
                        "step": "confirm_data",
                        "date": bdate,
                        "time": "12:00",
                        "city": city,
                        "conv_id": conversation_message_id,
                        "target_section": "destiny_card_update" if is_update else "destiny_card",
                        # QA 2026-12: без original_intent подтверждение уходило
                        # в общий global_cut (бесплатная генерация без записи карты).
                        # Деньги за предыдущий запуск уже возвращены выше - повторный
                        # вход через buy спишет честно один раз.
                        "original_intent": {"cmd": "buy", "type": "service", "key": "destiny_card_update" if is_update else "destiny_card"},
                    }
                    await set_user_state(vk_id, json.dumps(state_dict))

                    kb = Keyboard(inline=True)
                    kb.add(Callback("✅ ВЕРНО", payload={"cmd": "confirm_registration"}), color=KeyboardButtonColor.POSITIVE)
                    kb.row().add(Callback("🔄 ИЗМЕНИТЬ", payload={"cmd": "edit_onboarding_data"}), color=KeyboardButtonColor.NEGATIVE)

                    text = (
                        "🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\n"
                        "Чтобы я могла настроиться на твою энергию, пожалуйста, проверь верны ли твои данные:\n\n"
                        f"☾ Дата: {bdate}\n"
                        f"☾ Город: {city}\n"
                        "☾ Время: 12:00 (по умолчанию)\n\n"
                        "Всё верно? Энергия возвращена на баланс."
                    )
                    await ghost_edit(bot.api, peer_id, text, conversation_message_id=conversation_message_id, keyboard=kb.get_json())
                    return
            except Exception as e:
                logger.error(f"Error parsing VK data for destiny card: {e}")

            # Переводим на ввод данных
            await set_user_state(vk_id, json.dumps({"step": "waiting_birth_date", "target_section": "destiny_card_update" if is_update else "destiny_card", "original_intent": {"cmd": "buy", "type": "service", "key": "destiny_card_update" if is_update else "destiny_card"}}))
            await bot.api.messages.send(peer_id=peer_id, message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nДля расчета КАРТЫ СУДЬБЫ мне нужно заново настроиться на твою энергию. Энергия возвращена. Пожалуйста, введи свою ДАТУ рождения (например, 15.04.1990):", random_id=random.getrandbits(63))
            return

        birth_date = birth_data.get("date", "")

        # Если это обновление, берем уже существующий ID карты
        if is_update and user.get("destiny_card_data"):
            db_idx = int(user.get("destiny_card_data").get("card_id", 0))
        else:
            card_index = calculate_destiny_card(birth_date)
            # FIX (аудит 2026-11): 22-й аркан = МИР (завершение большого цикла,
            # идеально для Master Number 22). Раньше всё >= 22 молча схлопывалось
            # в Шута (0), и карта 21/22 была недостижима
            db_idx = card_index if card_index < 22 else 21

        from cards_data import get_card_data
        card_data = get_card_data(str(db_idx))

        from ai_service import generate_section
        active_skin = user.get("active_skin", "olesya")

        from cache import get_core_profile
        core_profile = await get_core_profile(vk_id)

        # Специальный промпт для карты судьбы
        # FIX (аудит 2026-11-10): sex_val хранится внутри purchased_sections,
        # а не на верхнем уровне - гендер-инструкция всегда была нейтральной
        purchased_meta = user.get("purchased_sections", {}) or {}
        res_data = await generate_section(
            "destiny_card", birth_date, birth_data.get("time", ""),
            birth_data.get("city", ""), core_profile,
            user.get("first_name", "Адепт"), purchased_meta.get("sex_val", 0),
            skin=active_skin, card_id=str(db_idx), card_data=card_data,
            return_json=True,
            purchased_skins=user.get("purchased_skins", [])
        )

        res_text = res_data.get("text", "") if isinstance(res_data, dict) else res_data

        # 18+ пост-фильтр готового текста (аудит 2026-11)
        from ai_service import filter_forbidden_content

        res_text = filter_forbidden_content(res_text)

        # ERROR_RPM_LIMIT / ERROR_AI_UNAVAILABLE - маркеры сбоя генерации:
        # раньше сохранялись как купленный текст разбора (аудит 2026-11)
        if not res_text or res_text in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            await stop_dynamic_typing(peer_id)
            await _refund_once()
            await bot.api.messages.send(peer_id=peer_id, message="🛑 Оракул перегружен. Энергия возвращена на баланс, попробуй через минуту.", random_id=random.getrandbits(63))
            return

        # Сохраняем последний разбор в Redis на 24 часа
        from cache import set_latest_reading, add_reading_to_history, set_destiny_card_data, get_readings_history
        await set_latest_reading(vk_id, res_text, data=res_data if isinstance(res_data, dict) else None)

        # Сохраняем в историю в Redis
        await add_reading_to_history(vk_id, {
            "title": "⭐ КАРТА СУДЬБЫ",
            "date": datetime.datetime.now().strftime("%d.%m.%Y"),
            "text": res_text,
            "section": "destiny_card",
            "is_destiny": True
        })

        # Сохраняем данные карты в Redis
        destiny_payload = {
            "card_id": str(db_idx),
            "text": res_text,
            "date": datetime.datetime.now().strftime("%d.%m.%Y"),
            "interesting_facts": res_data.get("interesting_facts", "") if isinstance(res_data, dict) else ""
        }
        await set_destiny_card_data(vk_id, destiny_payload)
        # И в БД навсегда: карта продается как "доступна в профиле навсегда",
        # а жила только 24 часа в Redis (QA-аудит 2026-11)
        await update_user(vk_id, {"destiny_card_data": destiny_payload})

        # Получаем обновленную историю из Redis и сохраняем её в БД
        history = await get_readings_history(vk_id)
        update_data = {"readings_history": history}
        await update_user(vk_id, update_data)

        typing_msg_id = await stop_dynamic_typing(peer_id)

        header = f"⭐ ТВОЯ КАРТА СУДЬБЫ: {card_data.get('name')} ⭐\n------------------\n\n"
        att = await upload_local_photo(bot.api, f"{db_idx}.jpeg", peer_id=vk_id)

        # Кастомная клавиатура с кнопкой ОБНОВИТЬ
        kb_final = Keyboard(inline=True)
        kb_final.add(Callback("📜 ПОЛНЫЙ PDF-ОТЧЕТ", payload={"cmd": "gen_pdf", "section": "destiny_card", "card": str(db_idx)}), color=KeyboardButtonColor.POSITIVE)
        kb_final.row()
        kb_final.add(Callback("⭐️ Оценить прогноз", payload={"cmd": "show_rating", "section": "destiny_card", "card": str(db_idx)}), color=KeyboardButtonColor.PRIMARY)
        kb_final.row()
        kb_final.add(Callback("🔄 ОБНОВИТЬ (1000 ✨)", payload={"cmd": "confirm_buy", "type": "service", "key": "destiny_card_update"}), color=KeyboardButtonColor.PRIMARY)
        kb_final.row()
        kb_final.add(Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}), color=KeyboardButtonColor.SECONDARY)

        await ghost_edit(
            bot.api,
            peer_id,
            header + res_text,
            message_id=typing_msg_id,
            conversation_message_id=conversation_message_id,
            attachment=att,
            keyboard=kb_final.get_json()
        )

    except Exception as e:
        logger.error(f"Error generating destiny card: {e}")
        await stop_dynamic_typing(peer_id)
        # Возвращаем энергию в случае ошибки (атомарно, однократно - ауд 2026-11-10)
        await _refund_once()
        await bot.api.messages.send(peer_id=peer_id, message="🛑 Произошла ошибка при обращении к звездам. Энергия возвращена.", random_id=random.getrandbits(63))
