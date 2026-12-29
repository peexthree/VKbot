import os
import random
import asyncio
import datetime
import json
import re
import hashlib
import tempfile
from loguru import logger
from vkbottle import Keyboard, Callback, KeyboardButtonColor
from database import get_user, update_user, set_user_state
from modules.bot_init import bot
from ai_service import generate_section, extract_tags
from modules.utils import (
    ghost_edit,
    start_dynamic_typing,
    stop_dynamic_typing,
    extract_msg_id,
)
from cache import acquire_lock, release_lock


def synthesize_chat_text(res_data: dict, target_section: str) -> str:
    if "geom_analysis" in res_data:
        chat_text = (
            f"🎨 СИГИЛ-МАСТЕР: ПЕЧАТЬ ИЗОБИЛИЯ\n\n"
            f"✦ САКРАЛЬНАЯ ГЕОМЕТРИЯ ЗНАКА:\n{res_data.get('geom_analysis', '')}\n\n"
            f"✦ РИТУАЛ МЕНТАЛЬНОЙ АКТИВАЦИИ:\n{res_data.get('activation_ritual', '')}\n\n"
            f"✦ ЭНЕРГЕТИЧЕСКИЙ ВЕКТОР:\n{res_data.get('energy_vector', '')}"
        )
        focus_mantras = res_data.get("focus_mantras")
        if focus_mantras:
            if isinstance(focus_mantras, list):
                focus_mantras_text = "\n".join([f"- {m}" for m in focus_mantras])
            else:
                focus_mantras_text = str(focus_mantras)
            chat_text += f"\n\n✦ МАНТРЫ ФИКСАЦИИ СОЗНАНИЯ:\n{focus_mantras_text}"
        return chat_text

    elif "iris_or_line_decoding" in res_data:
        headers_b = {
            "oculomancy": ("👁 ОКУЛОМАНТИЯ", "ЗЕРКАЛО ДУШИ И ПОРТРЕТ", "СКРЫТЫЕ УЯЗВИМОСТИ", "РАСКРЫТИЕ ДАРА", "ПРАКТИКА СОНАСТРОЙКИ"),
            "palmistry": ("✋ ХИРОМАНТИЯ", "РАЗБОР ЛИНИЙ ЛАДОНИ", "ЗОНЫ НАПРЯЖЕНИЯ И РАЗВИЛКИ", "ВЕКТОР РОСТА", "МУДРА ГАРМОНИЗАЦИИ"),
            "dream": ("🌙 СОННИК", "РАСШИФРОВКА СИМВОЛОВ СНА", "ЧТО СКРЫВАЕТ ПОДСОЗНАНИЕ", "ГЛАВНЫЙ СМЫСЛ И СОВЕТ", "ПРАКТИКА РАБОТЫ СО СНОМ"),
        }
        title_b, h1, h2, h3, h4 = headers_b.get(target_section, headers_b["dream"])
        # Иногда модель возвращает опечатку ключа вместо intuition_unlk (intuition_unlock / gift_reveal)
        v1 = (res_data.get("iris_or_line_decoding") or "").strip()
        v2 = (res_data.get("spiritual_vulnerability") or "").strip()
        v3 = (
            res_data.get("intuition_unlk")
            or res_data.get("intuition_unlock")
            or res_data.get("gift_reveal")
            or res_data.get("intuition")
            or ""
        ).strip()
        v4 = (res_data.get("daily_mudras") or res_data.get("practice") or "").strip()
        blocks = [f"✦ {h}:\n{v}" for h, v in ((h1, v1), (h2, v2), (h3, v3), (h4, v4)) if v]
        return f"{title_b}\n\n" + "\n\n".join(blocks)

    elif "message_from_abyss" in res_data:
        headers_c = {
            "egyptian_oracle": ("🏺 ЕГИПЕТСКИЙ ОРАКУЛ", "ПОСЛАНИЕ БОГОВ ГЕЛИОПОЛЯ", "СКРЫТЫЕ РЕСУРСЫ", "ПРЕДУПРЕЖДЕНИЕ СВИТКОВ", "ЖРЕЧЕСКАЯ ПРАКТИКА"),
            "shadow_oracle": ("👤 ТЕНЕВОЙ ОРАКУЛ ЛИЛИТ", "ВЕЩАНИЕ ТЕНЕВЫХ РУН", "СИЛА ВНУТРЕННЕЙ ТЕНИ", "САКРАЛЬНОЕ ТАБУ", "ПРАКТИКА ИНТЕГРАЦИИ ТЕНИ"),
            "totem": ("🐾 ТОТЕМНЫЙ ПРОВОДНИК", "ТВОЙ ТОТЕМНЫЙ ЗВЕРЬ", "ПЛЮСЫ И МИНУСЫ ТОТЕМА", "ЧТО ОСЛАБЛЯЕТ ТОТЕМ", "ПОСЛАНИЕ И ПРАКТИКА СОНАСТРОЙКИ"),
            "karma": ("🧬 КАРМИЧЕСКИЙ НАВИГАТОР", "ПРОШЛОЕ ВОПЛОЩЕНИЕ", "КАРМИЧЕСКИЙ ДОЛГ И УРОК", "КАРМИЧЕСКИЕ ЛОВУШКИ", "КЛЮЧ ОСВОБОЖДЕНИЯ"),
        }
        title_c, h1, h2, h3, h4 = headers_c.get(target_section, headers_c["egyptian_oracle"])
        chat_text = (
            f"{title_c}\n\n"
            f"✦ {h1}:\n{res_data.get('message_from_abyss', '')}\n\n"
            f"✦ {h2}:\n{res_data.get('shadow_integration', '')}\n\n"
            f"✦ {h3}:\n{res_data.get('sacred_taboo', '')}\n\n"
            f"✦ {h4}:\n{res_data.get('astral_totem_ritual', '')}"
        )
        return chat_text

    elif "macrocosm_resonance" in res_data:
        headers_d = {
            "alchemist": ("🧪 ЦИФРОВОЙ АЛХИМИК", "ТВОЙ ПЕРВОЭЛЕМЕНТ", "ФОРМУЛА БАЛАНСА", "ПРАКТИКА ГАРМОНИЗАЦИИ", "СТАТУС БАЛАНСА"),
            "charoslov": ("🌾 СЛАВЯНСКИЙ ЧАРОСЛОВ", "ЭНЕРГИЯ ДНЯ", "ЗАГОВОР-ОБЕРЕГ", "ОБРЯД НА СЕГОДНЯ", "ОБЕРЕЖНЫЙ СТАТУС"),
            "chrono": ("⏱ ХРОНО-ПРОГНОЗ", "ПИКИ СИЛЫ И ВЕДЬМИНСКИЕ ЧАСЫ", "ЭЗОТЕРИЧЕСКИЙ ТАЙМ-МЕНЕДЖМЕНТ", "РИТУАЛ ПИКОВОГО ЧАСА", "СТАТУС РИТМА"),
            "astro_geo": ("🗺 АСТРО-КАРТОГРАФИЯ", "ЭНЕРГЕТИКА МЕСТА ПО СФЕРАМ", "ВЕРДИКТ ДЛЯ ТЕБЯ", "СОНАСТРОЙКА С МЕСТОМ", "РЕЗОНАНС МЕСТА"),
        }
        title_d, h1, h2, h3, h4 = headers_d.get(target_section, headers_d["astro_geo"])
        chat_text = (
            f"{title_d}\n\n"
            f"✦ {h1}:\n{res_data.get('macrocosm_resonance', '')}\n\n"
            f"✦ {h2}:\n{res_data.get('balance_formula', '')}\n\n"
            f"✦ {h3}:\n{res_data.get('space_alignment', '')}"
        )
        status = res_data.get("cosmic_frequency_status")
        if status:
            chat_text += f"\n\n⚡ {h4}: {status}"
        return chat_text

    elif "tarot_arcana_analysis" in res_data:
        headers_e = {
            "antitaro": ("🃏 ЧЕСТНЫЙ ВЗГЛЯД (АНТИ-ТАРО)", "КОРЕНЬ ПРОБЛЕМЫ", "ПЛАН ДЕЙСТВИЙ ПРЯМО СЕЙЧАС", "ОПОРНЫЕ ТЕЗИСЫ"),
            "synastry": ("❤️ ПОРТРЕТ ВАШЕГО СОЮЗА", "КАРМИЧЕСКАЯ ЗАДАЧА И ЗОНЫ ТРЕНИЯ", "КАК УКРЕПИТЬ ОТНОШЕНИЯ", "НАСТРОЙКИ ДЛЯ ПАРЫ"),
            "sex": ("🔥 ПРИРОДА ТВОЕЙ СТРАСТИ", "СКРЫТЫЕ БАРЬЕРЫ В БЛИЗОСТИ", "КАК РАСКРЫТЬ МАГНЕТИЗМ", "АФФИРМАЦИИ ПРИТЯЖЕНИЯ"),
            "money": ("💰 ТВОЙ ДЕНЕЖНЫЙ АРХЕТИП", "ГЛАВНЫЙ ФИНАНСОВЫЙ БЛОК", "ШАГИ К РОСТУ ДОХОДА", "ФИНАНСОВЫЕ УСТАНОВКИ"),
            "shadow": ("👹 ТВОЯ СКРЫТАЯ ТЕНЬ", "ТОЧКА ИСЦЕЛЕНИЯ", "КАК ПРЕВРАТИТЬ ТЕНЬ В СИЛУ", "АФФИРМАЦИИ ЦЕЛОСТНОСТИ"),
            "destiny_card": ("⭐ АРХЕТИП ТВОЕЙ СУДЬБЫ", "КАРМИЧЕСКИЕ ЗАДАЧИ ЖИЗНИ", "ГЛАВНЫЕ ОРИЕНТИРЫ ПУТИ", "АФФИРМАЦИИ ПРЕДНАЗНАЧЕНИЯ"),
            "final": ("🧭 ГЛАВНЫЙ ВЕКТОР ПУТИ", "ЧТО ОСТАВИТЬ ПОЗАДИ", "ОРИЕНТИРЫ ДВИЖЕНИЯ ВПЕРЁД", "НАПУТСТВИЯ ПУТИ"),
        }
        h1, h2, h3, h4 = headers_e.get(
            target_section,
            ("🔮 РАЗБОР АРКАНОВ", "КАРМИЧЕСКИЙ УРОК СИТУАЦИИ", "СОВЕТЫ ПО ВЫРАВНИВАНИЮ ЭНЕРГИИ", "САКРАЛЬНЫЕ АФФИРМАЦИИ"),
        )
        chat_text = (
            f"{h1}:\n{res_data.get('tarot_arcana_analysis', '')}\n\n"
            f"✦ {h2}:\n{res_data.get('karmic_lesson', '')}\n\n"
            f"✦ {h3}:\n{res_data.get('energy_alignment_tips', '')}"
        )
        da_val = res_data.get("daily_affirmations")
        if da_val:
            if isinstance(da_val, list):
                da_text = "\n".join([f"- {a}" for a in da_val])
            else:
                da_text = str(da_val)
            chat_text += f"\n\n✦ {h4}:\n{da_text}"
        return chat_text

    return res_data.get("text", "")


async def process_payment_and_generate(
    vk_id: int, section: str, peer_id: int = None, conversation_message_id: int = None
):
    lock_key = f"process_payment_and_generate:{vk_id}"
    if not await acquire_lock(lock_key, ttl=300):
        return
    try:
        user = await get_user(vk_id)
        if not user:
            return

        # Определяем целевой ID для ЛС
        target_peer = peer_id or vk_id

        # Проверка данных в Redis перед генерацией
        from cache import get_temp_birth_data

        birth_data = await get_temp_birth_data(vk_id)

        # Для микро-инсайта, услуг и т.д. нам нужны данные
        # Новые тайные искусства тоже требуют данные рождения
        non_birth_sections = ["oracle", "antitaro", "egyptian_oracle", "shadow_oracle"]
        if not birth_data and section not in non_birth_sections:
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

                original_intent = {
                    "cmd": "process_payment_and_generate",
                    "section": section,
                }

                if bdate and city:
                    # Данные есть в ВК, предлагаем подтвердить
                    state_dict = {
                        "step": "confirm_data",
                        "date": bdate,
                        "time": "12:00",
                        "city": city,
                        "original_intent": original_intent,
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
                        "Чтобы я могла провести ритуал, пожалуйста, проверь верны ли твои данные:\n\n"
                        f"☾ Дата: {bdate}\n"
                        f"☾ Город: {city}\n"
                        "☾ Время: 12:00 (по умолчанию)\n\n"
                        "Всё верно?"
                    )
                    if conversation_message_id:
                        await ghost_edit(
                            bot.api,
                            target_peer,
                            text,
                            conversation_message_id=conversation_message_id,
                            keyboard=kb.get_json(),
                        )
                    else:
                        await bot.api.messages.send(
                            peer_id=target_peer,
                            message=text,
                            keyboard=kb.get_json(),
                            random_id=random.getrandbits(63),
                        )
                    return
            except Exception as e:
                logger.error(f"Error parsing VK data during process_payment: {e}")

            await set_user_state(
                vk_id,
                json.dumps(
                    {
                        "step": "waiting_birth_date",
                        "target_section": section,
                        "is_upsell": (section == "oracle_upsell"),
                        "original_intent": {
                            "cmd": "process_payment_and_generate",
                            "section": section,
                        },
                    }
                ),
            )

            msg = "🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nЧтобы я могла продолжить чтение твоей судьбы, мне нужно заново настроиться на твою энергию. Шепни мне свою ДАТУ рождения (например, 15.04.1990):"
            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer, message=msg, random_id=random.getrandbits(63)
                )
            return

        if section == "micro_insight":
            active_skin = user.get("active_skin", "olesya")
            from modules.utils.consts import SKIN_DISPLAY_NAMES

            character_name = SKIN_DISPLAY_NAMES.get(active_skin, "Проводник")
            from ai_service import generate_text
            from modules.utils.logic import get_safe_tags

            b_info = f"{birth_data.get('date')} {birth_data.get('city')}"
            prompt = (
                f"Пользователь купил микро-инсайт. Его данные: {b_info}. "
                f"Теги: {get_safe_tags(user)}. "
                f"Дай ОДИН короткий, дерзкий и точный совет или предсказание на ближайший час. "
                f"Стиль: {active_skin} (имя: {character_name}). Максимум 2 предложения. Без жирного шрифта."
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    "✦ ПОЛУЧАЮ МИКРО-ИНСАЙТ...",
                    conversation_message_id=conversation_message_id,
                )

            insight = await generate_text(prompt, skin=active_skin, is_background=False)
            if not insight or insight == "ERROR_RPM_LIMIT":
                await handle_generation_failure(
                    vk_id,
                    target_peer,
                    "micro_insight",
                    conversation_message_id=conversation_message_id,
                )
                return

            msg = f"✦ ШЕПОТ МАТРИЦЫ ✦\n\n{insight}"
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В ГЛАВНОЕ МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )
            kb.row()
            kb.add(
                Callback("🔮 ВСЕ УСЛУГИ", payload={"cmd": "services_menu"}),
                color=KeyboardButtonColor.PRIMARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        purchased = user.get("purchased_sections", {})
        if section == "all":
            logger.warning(f"USER {vk_id} PURCHASED ALL_SECTIONS PACKAGE (3000 energy)")
            purchased.update(
                {
                    "sex": True,
                    "money": True,
                    "shadow": True,
                    "final": True,
                    "all": True,
                    "destiny_card_purchased": True,
                    "synastry": True,
                }
            )
            await update_user(
                vk_id, {"purchased_sections": purchased, "has_full_chart": True}
            )

            msg = "👑 ПАКЕТ УСПЕШНО АКТИВИРОВАН\n\nВсе Врата твоей натальной карты полностью открыты: Сексуальность, Богатство, Теневая матрица, Путь, а также Совместимость и Карта Судьбы.\n\nКаждое откровение теперь доступно тебе подробно в любое время!"
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В ГЛАВНОЕ МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.PRIMARY,
            )
            kb.row()
            kb.add(
                Callback("🔮 ВСЕ УСЛУГИ", payload={"cmd": "services_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )

        elif section == "oracle":
            # QA 2026-12: мёртвый флаг oracle_access удалён - его никто не читал
            # как доступ (проверки смотрят purchased["oracle"]), он только
            # мусорил в purchased_sections и статистике админки
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_oracle_question"}')

            msg = "🔮 ОРАКУЛ АКТИВИРОВАН\n\nКанал связи со звездами настроен и готов воспринять твой запрос.\n\nНАПИШИ СВОЙ ВОПРОС СУДЬБЕ 👇"
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        elif section == "oculomancy":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, "waiting_oculomancy_photo")
            from modules.states import MyStates

            await bot.state_dispenser.set(
                target_peer,
                MyStates.WAITING_OCULOMANCY_PHOTO,
                raw_json="waiting_oculomancy_photo",
            )

            msg = (
                "✅ ОПЛАТА ПРОШЛА.\n\n"
                "Для проведения ритуала Окуломантии пришли, пожалуйста, крупное фото своего глаза:\n\n"
                "• Хорошее освещение и чёткость узора радужки\n"
                "• Глаз широко открыт и смотрит прямо в объектив\n"
                "• Сделайте фото без бликов и вспышки"
            )
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        elif section == "sigil":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_sigil_wish"}')
            from modules.states import MyStates

            await bot.state_dispenser.set(
                target_peer,
                MyStates.WAITING_SIGIL_WISH,
                raw_json='{"step": "waiting_sigil_wish"}',
            )

            msg = (
                "✅ ОПЛАТА ПРОШЛА.\n\n"
                "Напиши свое самое заветное желание или намерение (например, 'хочу закрыть сделку' или 'привлечь финансовый поток').\n\n"
                "Я переведу буквы твоего намерения в уникальный графический символ - сигил удачи ✨"
            )
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        elif section == "astro_geo":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_geo_location"}')
            from modules.states import MyStates

            await bot.state_dispenser.set(
                target_peer,
                MyStates.WAITING_GEO_LOCATION,
                raw_json='{"step": "waiting_geo_location"}',
            )

            msg = (
                "✅ ОПЛАТА ПРОШЛА.\n\n"
                "Напиши город или страну, которую планируешь посетить, переехать или где хочешь узнать силу своего притяжения (например, 'Париж' или 'Бали'):"
            )
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        elif section == "totem":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_totem_step1"}')

            from modules.keyboards import totem_quiz_step1_kb

            msg = (
                "🐾 АКТИВАЦИЯ ТОТЕМНОГО ПРОВОДНИКА\n\n"
                "Начнем шаманский медитативный квиз. Отключи лишние мысли и выбери время суток, когда твоя внутренняя сила ощущается наиболее мощно:"
            )
            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=totem_quiz_step1_kb(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=totem_quiz_step1_kb(),
                )
            return

        elif section == "karma":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_karma_step1"}')

            from modules.keyboards import karma_quiz_step1_kb

            msg = (
                "🧬 КАРМИЧЕСКИЙ НАВИГАТОР\n\n"
                "Запускаю синхронизацию с хрониками прошлых жизней. Доверься интуиции. Выбери сакральный символ, который притягивает твой взгляд в этот миг:"
            )
            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=karma_quiz_step1_kb(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=karma_quiz_step1_kb(),
                )
            return

        elif section == "synastry":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_synastry_name"}')

            msg = "❤️ АНАЛИЗ СОВМЕСТИМОСТИ АКТИВИРОВАН\n\nМатрица готова просчитать мантическое слияние ваших судеб.\n\nНАПИШИ ИМЯ ТВОЕГО ПАРТНЕРА 👇"
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        elif section == "palmistry":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_palmistry_photos"}')

            msg = (
                "✅ ОПЛАТА ПРОШЛА.\n\n"
                "Теперь для точного анализа пришли в одном сообщении две фотографии ладоней:\n\n"
                "• Левая ладонь (врожденный потенциал)\n"
                "• Правая ладонь (текущая реализация)\n\n"
                "Требования:\n"
                "- Хорошее освещение, ладонь полностью в кадре\n"
                "- Пальцы выпрямлены, крупный план"
            )
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        elif section == "dream":
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})
            await set_user_state(vk_id, '{"step": "waiting_dream_text"}')
            from modules.states import MyStates

            await bot.state_dispenser.set(
                target_peer,
                MyStates.WAITING_DREAM_TEXT,
                raw_json='{"step": "waiting_dream_text"}',
            )

            msg = (
                "✅ ОПЛАТА ПРОШЛА.\n\n"
                "Расскажи мне свой сон подробным текстом.\n\n"
                "Можно добавить:\n"
                "- Когда приснился (дата/время)\n"
                "- Настроение после пробуждения\n"
                "- Любые важные детали\n\n"
                "Чем подробнее опишешь — тем точнее будет разбор."
            )
            kb = Keyboard(inline=True)
            kb.add(
                Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                color=KeyboardButtonColor.SECONDARY,
            )

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
            return

        else:
            purchased[section] = True
            await update_user(vk_id, {"purchased_sections": purchased})

            await set_user_state(
                vk_id, f'{{"step": "global_cut", "target_section": "{section}"}}'
            )
            kb = Keyboard(inline=True)
            kb.add(
                Callback("✦ СДВИНУТЬ КОЛОДУ", payload={"cmd": "global_cut", "target": section}),
                color=KeyboardButtonColor.SECONDARY,
            )

            msg = "✨ РИТУАЛ НАЧАТ (ШАГ 2 ИЗ 3)\n\nДля настройки связи с матрицей требуется синхронизировать твои потоки энергии. Прикоснись к колоде, чтобы сдвинуть её."

            if conversation_message_id:
                await ghost_edit(
                    bot.api,
                    target_peer,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb.get_json(),
                )
            else:
                await bot.api.messages.send(
                    peer_id=target_peer,
                    message=msg,
                    random_id=random.getrandbits(63),
                    keyboard=kb.get_json(),
                )
    finally:
        await release_lock(lock_key)


async def execute_generation(
    vk_id: int,
    peer_id: int,
    target_section: str,
    partner_name: str,
    partner_date: str,
    card_id: str = None,
    card_data: dict = None,
    conversation_message_id: int = None,
):
    lock_key = f"execute_generation:{vk_id}"
    if not await acquire_lock(lock_key, ttl=300):
        return
    try:
        user = await get_user(vk_id)
        if not user:
            return

        # Анти-replay (аудит 2026-11): старые кнопки из истории чата
        # ("СДВИНУТЬ КОЛОДУ", "Повторить") больше не могут перезапустить
        # платный натальный разбор после того, как он уже состоялся.
        # Права проверяем так же, как use_section: флаг покупки, пакет "all",
        # has_full_chart или активная подписка.
        # QA 2026-12: разделы со своими прямыми флоу (oracle - process_oracle_final,
        # micro_insight - прямой generate_text, destiny - generate_destiny_card_logic)
        # через общую колоду global_draw запускаться не должны: раньше crafted/
        # старая кнопка давала общую генерацию в обход оплаты и своих шагов.
        DIRECT_ONLY_SECTIONS = {"oracle", "micro_insight", "destiny_card", "destiny_card_update"}
        if target_section in DIRECT_ONLY_SECTIONS:
            logger.warning(f"Anti-replay: direct-only section {target_section} via execute_generation for {vk_id}")
            await stop_dynamic_typing(peer_id)
            await ghost_edit(
                bot.api,
                peer_id,
                "🔒 Этот ритуал открывается из своего раздела в Каталоге услуг.",
                conversation_message_id=conversation_message_id,
            )
            return

        NATAL_SECTIONS = {"sex", "money", "shadow", "final", "synastry"}
        # Анти-replay для одноразовых секций (аудит 2026-11-10): флаг
        # purchased[section] ставится при оплате и сбрасывается после успешной
        # генерации - старые кнопки/квизы больше не перезапускают платный контент.
        # Пакет "all" покрывает только натальные разделы (см. has_permanent_access),
        # VIP-безлимит - только palmistry/dream
        ONE_SHOT_SECTIONS = {
            "antitaro", "oculomancy", "sigil", "astro_geo", "totem",
            "karma", "palmistry", "dream", "alchemist", "chrono",
            "charoslov", "egyptian_oracle", "shadow_oracle",
        }
        if target_section in NATAL_SECTIONS:
            _p = user.get("purchased_sections", {}) or {}
            from modules.utils.logic import is_vip_unlimited

            has_generation_right = (
                _p.get(target_section)
                or _p.get("all")
                or user.get("has_full_chart")
                or is_vip_unlimited(user)
            )
            if not has_generation_right:
                logger.warning(f"Anti-replay: {vk_id} попытался перезапустить {target_section} без прав")
                await stop_dynamic_typing(peer_id)
                await ghost_edit(
                    bot.api,
                    peer_id,
                    "🔒 Врата этого ритуала закрыты. Открой его заново через Каталог услуг.",
                    conversation_message_id=conversation_message_id,
                )
                return
        elif target_section in ONE_SHOT_SECTIONS:
            _p = user.get("purchased_sections", {}) or {}
            from modules.utils.logic import is_vip_unlimited

            vip_covers = target_section in ("palmistry", "dream") and is_vip_unlimited(user)
            if not (_p.get(target_section) or vip_covers):
                logger.warning(f"Anti-replay: {vk_id} попытался перезапустить {target_section} без прав")
                await stop_dynamic_typing(peer_id)
                await ghost_edit(
                    bot.api,
                    peer_id,
                    "🔒 Врата этого ритуала закрыты. Открой его заново через Каталог услуг.",
                    conversation_message_id=conversation_message_id,
                )
                return

        # Анти-replay Карты Дня: кулдаун проверяем и здесь, а не только на входе
        # в фичу (старые кнопки "СДВИНУТЬ КОЛОДУ" не должны давать +100 ✨ повторно)
        if target_section == "card_of_day":
            _p = user.get("purchased_sections", {}) or {}
            _last_used = _p.get("card_of_day_last_used")
            if _last_used:
                try:
                    _last_time = datetime.datetime.fromisoformat(
                        _last_used.replace("Z", "+00:00")
                    )
                    if (
                        datetime.datetime.now(datetime.timezone.utc) - _last_time
                    ).total_seconds() < 24 * 3600:
                        await stop_dynamic_typing(peer_id)
                        await ghost_edit(
                            bot.api,
                            peer_id,
                            "Ты уже получил напутствие на сегодня. Возвращайся завтра или спроси совета у Оракула ✨",
                            conversation_message_id=conversation_message_id,
                        )
                        return
                except (ValueError, TypeError):
                    pass

        # Мгновенная реакция: заглушка перед стартом тяжелых процессов
        wait_msg = "🔮 Оракул настраивает связь с инфополем, подожди немного..."
        if conversation_message_id:
            conversation_message_id = await ghost_edit(
                bot.api,
                peer_id,
                wait_msg,
                conversation_message_id=conversation_message_id,
            )
        else:
            resp = await bot.api.messages.send(
                peer_id=peer_id, message=wait_msg, random_id=random.getrandbits(63)
            )
            conversation_message_id = extract_msg_id(resp)

        # Если мы не редактируем старое сообщение, то dynamic_typing создаст новое
        await start_dynamic_typing(
            bot.api, peer_id, conversation_message_id=conversation_message_id
        )

        # Инициализация ДО try: переменные объявлены здесь, чтобы finally
        # не кидал UnboundLocalError при пустом ответе ИИ (двойной рефанд, QA-аудит)
        sigil_img_path = None
        eye_img_path = None

        try:
            p = user.get("purchased_sections", {})
            active_skin = user.get("active_skin", "olesya")
            from modules.utils.logic import get_safe_tags

            tags = get_safe_tags(user)

            # Улучшенное получение имени и пола
            u_name = user.get("first_name") or p.get("first_name", "Адепт")
            u_sex = user.get("sex_val") if "sex_val" in user else p.get("sex_val", 0)

            current_date_str = datetime.datetime.now().strftime("%d.%m.%Y")

            await bot.api.messages.set_activity(peer_id=peer_id, type="typing")

            image_urls = None
            if target_section == "palmistry":
                from cache import redis_client

                res = await redis_client.get(f"palmistry_photos:{vk_id}")
                if res:
                    image_urls = json.loads(res)
            elif target_section == "oculomancy":
                from cache import redis_client

                res = await redis_client.get(f"oculomancy_photo:{vk_id}")
                if res:
                    eye_url = res.decode() if isinstance(res, bytes) else res
                    image_urls = [eye_url]

            if target_section == "dream":
                from cache import redis_client

                dream_text = await redis_client.get(f"dream_text:{vk_id}")
                if dream_text:
                    partner_date = (
                        dream_text.decode()
                        if isinstance(dream_text, bytes)
                        else dream_text
                    )
            elif target_section == "sigil":
                from cache import redis_client

                wish_text = await redis_client.get(f"sigil_wish:{vk_id}")
                if wish_text:
                    partner_date = (
                        wish_text.decode()
                        if isinstance(wish_text, bytes)
                        else wish_text
                    )
            elif target_section == "astro_geo":
                from cache import redis_client

                loc_text = await redis_client.get(f"astro_geo_loc:{vk_id}")
                if loc_text:
                    partner_date = (
                        loc_text.decode() if isinstance(loc_text, bytes) else loc_text
                    )
            elif target_section in ["totem", "karma"]:
                # partner_date содержит переданные ответы квизов
                pass

            from cache import get_birth_data_or_fallback

            birth_data = await get_birth_data_or_fallback(vk_id, user)
            if not birth_data:
                # В теории мы уже проверили это в process_payment_and_generate, но для надежности
                await stop_dynamic_typing(peer_id)

                original_intent = {
                    "cmd": "execute_generation",
                    "target_section": target_section,
                    "partner_name": partner_name,
                    "partner_date": partner_date,
                    "card_id": card_id,
                    "card_data": card_data,
                }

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

                    if bdate and city:
                        # Данные есть в ВК, предлагаем подтвердить
                        state_dict = {
                            "step": "confirm_data",
                            "date": bdate,
                            "time": "12:00",
                            "city": city,
                            "conv_id": conversation_message_id,
                            "original_intent": original_intent,
                        }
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
                                "🔄 ИЗМЕНИТЬ", payload={"cmd": "edit_onboarding_data"}
                            ),
                            color=KeyboardButtonColor.NEGATIVE,
                        )

                        text = (
                            "🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\n"
                            "Чтобы я могла завершить ритуал, пожалуйста, проверь верны ли твои данные:\n\n"
                            f"☾ Дата: {bdate}\n"
                            f"☾ Город: {city}\n"
                            "☾ Время: 12:00 (по умолчанию)\n\n"
                            "Всё верно?"
                        )
                        if conversation_message_id:
                            await ghost_edit(
                                bot.api,
                                peer_id,
                                text,
                                conversation_message_id=conversation_message_id,
                                keyboard=kb.get_json(),
                            )
                        else:
                            await bot.api.messages.send(
                                peer_id=peer_id,
                                message=text,
                                keyboard=kb.get_json(),
                                random_id=random.getrandbits(63),
                            )
                        return
                except Exception as e:
                    logger.error(
                        f"Error parsing VK data during execute_generation: {e}"
                    )

                await set_user_state(
                    vk_id,
                    json.dumps(
                        {
                            "step": "waiting_birth_date",
                            "target_section": target_section,
                            "original_intent": original_intent,
                        }
                    ),
                )
                await bot.api.messages.send(
                    peer_id=peer_id,
                    message="🔮 ДАННЫЕ СТЕРТЫ В ЦЕЛЯХ БЕЗОПАСНОСТИ\n\nЧтобы завершить ритуал, шепни мне дату своего рождения (например, 15.04.1990):",
                    random_id=random.getrandbits(63),
                )
                return

            from cache import get_core_profile

            core_profile = await get_core_profile(vk_id)

            try:
                res_data = await generate_section(
                    target_section,
                    birth_data.get("date"),
                    birth_data.get("time"),
                    birth_data.get("city"),
                    core_profile,
                    u_name,
                    u_sex,
                    partner_name=partner_name,
                    partner_date=partner_date,
                    skin=active_skin,
                    card_id=card_id,
                    card_data=card_data,
                    tags=tags,
                    return_json=True,
                    current_date=current_date_str,
                    image_urls=image_urls,
                    purchased_skins=user.get("purchased_skins", []),
                )
            except Exception as e:
                logger.error(f"AI Generation exception for {target_section}: {e}")
                await handle_generation_failure(
                    vk_id,
                    peer_id,
                    target_section,
                    conversation_message_id=conversation_message_id,
                    partner_name=partner_name,
                    partner_date=partner_date,
                    card_id=card_id,
                )
                return

            if isinstance(res_data, dict):
                res_text = synthesize_chat_text(res_data, target_section)
            else:
                res_text = res_data

            # 18+ пост-фильтр готового текста (аудит 2026-11): json_mode
            # обходил промптовый STOP_WORDS-фильтр
            from ai_service import filter_forbidden_content

            res_text = filter_forbidden_content(res_text)

            # ERROR_AI_UNAVAILABLE - маркер полного фейла генерации из generate_section
            # (раньше текст "Ошибка генерации." сохранялся как успешный разбор,
            #  а покупка сбрасывалась без рефанда - см. аудит 2026-11)
            if res_text == "ERROR_RPM_LIMIT" or "ERROR_AI_UNAVAILABLE" in res_text:
                msg = "Оракул перегружен космической энергией. Попробуй запустить ритуал через 30 секунд ✨"
                await stop_dynamic_typing(peer_id)
                from modules.keyboards import vertical_kb

                kb = vertical_kb(
                    [],
                    nav_buttons=[
                        (
                            "🔄 Повторить",
                            {
                                "cmd": "retry_generation",
                                "section": target_section,
                                "p_name": partner_name,
                                "p_date": partner_date,
                                "c_id": card_id,
                            },
                            KeyboardButtonColor.PRIMARY,
                        ),
                        ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY),
                    ],
                )
                await ghost_edit(
                    bot.api,
                    peer_id,
                    msg,
                    conversation_message_id=conversation_message_id,
                    keyboard=kb,
                )
                return

            if res_text:
                # 1. Очистка от ВСТУПЛЕНИЕ
                res_text = re.sub(r"(?i)\bВСТУПЛЕНИЕ\b", "", res_text)
                # 2. Очистка от артефактов экранирования (n/nn) и запрещенных символов
                # Сначала заменяем строковые \n на реальные переносы строк, чтобы избежать появления "n" или "nn"
                res_text = res_text.replace("\\\\n", "\n").replace("\\n", "\n")
                res_text = (
                    res_text.replace("#", "")
                    .replace("*", "")
                    .replace("|", "")
                    .replace("\\", "")
                )

                # Чистый текст для истории и PDF (без меток и добавок чата)
                full_reading_text = re.sub(
                    r"(?i)ID[-_\s]?[ТT][АA][РRРP][ОO]:\s*\d+", "", res_text
                ).strip()

                # 3. Программный заголовок для хиромантии и сонника
                if target_section == "palmistry":
                    if not full_reading_text.upper().startswith("ХИРОМАНТИЯ"):
                        full_reading_text = "ХИРОМАНТИЯ\n\n" + full_reading_text
                elif target_section == "dream":
                    if not full_reading_text.upper().startswith("СОННИК"):
                        full_reading_text = "СОННИК\n\n" + full_reading_text

                display_text = full_reading_text

                # Сохраняем в историю в Redis (вместо Supabase)
                titles = {
                    "sex": "Сексуальность",
                    "money": "Богатство",
                    "shadow": "Тень",
                    "final": "Путь",
                    "synastry": "Синастрия",
                    "oracle": "Оракул",
                    "antitaro": "Антитаро",
                    "report": "Разбор",
                    "card_of_day": "Карта дня",
                    "palmistry": "Хиромантия",
                    "dream": "Толкование сна",
                    "oculomancy": "Окуломантия",
                    "sigil": "Сигил-Мастер",
                    "karma": "Карма-Навигатор",
                    "totem": "Тотем-Проводник",
                    "astro_geo": "Астро-Карты",
                    "alchemist": "Алхимик Кода",
                    "egyptian_oracle": "Оракул Египта",
                    "shadow_oracle": "Теневой Оракул",
                    "chrono": "Хроно-Прогноз",
                    "charoslov": "Чарослов Дня",
                }

                # Pillow генерация для Окуломантии и Сигилов
                sigil_img_path = None
                eye_img_path = None

                if target_section == "sigil" and partner_date:
                    sigil_img_path = os.path.join("cards", f"sigil_{vk_id}.jpeg")
                    from modules.tarot.secret_arts_logic import generate_sigil_image

                    await asyncio.to_thread(
                        generate_sigil_image, partner_date, sigil_img_path
                    )
                elif target_section == "oculomancy" and image_urls:
                    eye_img_path = os.path.join("cards", f"eye_{vk_id}.jpeg")
                    from modules.tarot.secret_arts_logic import process_oculomancy_eye

                    await asyncio.to_thread(
                        process_oculomancy_eye, image_urls[0], eye_img_path
                    )

                # Если это сигил или окуломантия, сохраняем пути к картинкам в редис данных для PDF
                latest_data_to_store = (
                    res_data if isinstance(res_data, dict) else {"text": res_text}
                )
                if isinstance(latest_data_to_store, dict):
                    if "text" not in latest_data_to_store or not latest_data_to_store["text"]:
                        latest_data_to_store["text"] = display_text
                if sigil_img_path:
                    latest_data_to_store["sigil_photo"] = (
                        "cards/sigil_" + str(vk_id) + ".jpeg"
                    )
                    latest_data_to_store["sigil_wish"] = partner_date
                if eye_img_path:
                    latest_data_to_store["eye_photo"] = (
                        "cards/eye_" + str(vk_id) + ".jpeg"
                    )
                    if image_urls:
                        latest_data_to_store["eye_url"] = image_urls[0]

                history_item = {
                    "title": titles.get(target_section, "Разбор"),
                    "date": datetime.datetime.now().strftime("%d.%m.%Y"),
                    "text": display_text,
                    "section": target_section,
                    "data": latest_data_to_store,
                }
                if target_section == "synastry" and partner_name:
                    history_item["partner_name"] = partner_name

                from cache import (
                    set_latest_reading,
                    add_reading_to_history,
                    get_readings_history,
                )

                await add_reading_to_history(vk_id, history_item)
                await set_latest_reading(vk_id, display_text, data=latest_data_to_store)

                # Получаем обновленную историю из Redis для проверки достижений и сохранения в БД
                history = await get_readings_history(vk_id)

                save_data = {}
                save_data["readings_history"] = history

                # Сбрасываем флаг покупки, если нет вечного или VIP доступа
                purchased = user.get("purchased_sections", {})

                # Пакет "Все Расклады" (all) покрывает только натальные разделы и совместимость
                is_natal_section = target_section in [
                    "sex",
                    "money",
                    "shadow",
                    "final",
                    "synastry",
                ]
                has_permanent_access = (
                    purchased.get("all") or user.get("has_full_chart")
                ) and is_natal_section

                # VIP-безлимит покрывает Хиромантию и Сонник на 30 дней
                from modules.utils.logic import is_vip_unlimited

                vip_unlimited = target_section in [
                    "palmistry",
                    "dream",
                ] and is_vip_unlimited(user)

                if target_section in purchased:
                    # Сбрасываем флаг, если это не натальный раздел при купленном "all"
                    # и не безлимитный раздел при активном VIP
                    if not has_permanent_access and not vip_unlimited:
                        purchased[target_section] = False
                    save_data["purchased_sections"] = purchased

                # Награда за Карту Дня (атомарно, без read-modify-write)
                if target_section == "card_of_day":
                    from database.users import add_energy

                    await add_energy(vk_id, 100)
                    save_data["visit_streak"] = user.get("visit_streak", 0) + 1
                    purchased["card_of_day_last_used"] = datetime.datetime.now(
                        datetime.timezone.utc
                    ).isoformat()
                    save_data["purchased_sections"] = purchased

                # latest_reading_data больше не сохраняем в Supabase

                # --- ИНКРЕМЕНТ СЧЕТЧИКОВ ПРОГРЕССА ---
                save_data["rituals_count"] = (user.get("rituals_count", 0) or 0) + 1

                if target_section == "dream":
                    save_data["dreams_analyzed_count"] = (
                        user.get("dreams_analyzed_count", 0) or 0
                    ) + 1

                if target_section == "synastry" and partner_name and partner_date:
                    p_hash = hashlib.md5(
                        f"{partner_name.lower().strip()}{partner_date.strip()}".encode()
                    ).hexdigest()
                    hashes = user.get("compatibility_partners_hashes", [])
                    if not isinstance(hashes, list):
                        hashes = []
                    if p_hash not in hashes:
                        hashes.append(p_hash)
                        save_data["compatibility_partners_hashes"] = hashes
                        save_data["compatibility_partners_count"] = (
                            user.get("compatibility_partners_count", 0) or 0
                        ) + 1
                # ------------------------------------

                await update_user(vk_id, save_data)

                async def extract_and_save_tags(v_id: int, text: str):
                    new_tags = await extract_tags(text)
                    if new_tags:
                        # Теги накапливаются (последние 10), а не перезаписываются:
                        # 1 разбор по снам не должен стирать 10 финансовых (аудит 2026-11)
                        _u = await get_user(v_id)
                        old_tags = (_u or {}).get("tags") or []
                        if not isinstance(old_tags, list):
                            old_tags = []
                        merged_tags = list(dict.fromkeys(old_tags + new_tags))[-10:]
                        await update_user(v_id, {"tags": merged_tags})
                        if "выход-из-кризиса" in new_tags and "свобода" in new_tags:
                            from modules.skins import unlock_skin

                            await unlock_skin(bot.api, v_id, "honest_oracle")

                asyncio.create_task(extract_and_save_tags(vk_id, res_text))

                # --- Ачивки ---
                from modules.skins import unlock_skin
                from modules.utils.logic import calculate_user_rank

                # ai_mom: 30 генераций
                if len(history) >= 30:
                    await unlock_skin(bot.api, vk_id, "ai_mom")

                # pythia: 10 снов
                dream_count = sum(1 for h in history if h.get("section") == "dream")
                if dream_count >= 10:
                    await unlock_skin(bot.api, vk_id, "pythia")

                # freud: 3 разных партнера в синастрии
                synastry_partners = {
                    h.get("partner_name")
                    for h in history
                    if h.get("section") == "synastry" and h.get("partner_name")
                }
                if len(synastry_partners) >= 3:
                    await unlock_skin(bot.api, vk_id, "freud")

                # Уровень и ранг для дальнейших проверок
                user_for_level = {
                    **user,
                    **save_data,
                }  # Совмещаем текущие данные и новые для расчета
                level, _ = calculate_user_rank(user_for_level)

                # anubis: 5 уровень + все разделы
                used_sections = {h.get("section") for h in history}
                core_sections = {
                    "sex",
                    "money",
                    "shadow",
                    "final",
                    "synastry",
                    "palmistry",
                    "dream",
                    "oracle",
                    "antitaro",
                }
                if level >= 5 and core_sections.issubset(used_sections):
                    await unlock_skin(bot.api, vk_id, "anubis")

                # fluffy: приглашенные друзья достигли 3 уровня
                if level >= 3 and not user.get("level_3_counted"):
                    await update_user(vk_id, {"level_3_counted": True})

                    referrer_id = purchased.get("referrer_id")
                    if referrer_id:
                        referrer = await get_user(referrer_id)
                        if referrer:
                            current_active_refs = (
                                referrer.get("active_referrals_count", 0) or 0
                            ) + 1
                            await update_user(
                                referrer_id,
                                {"active_referrals_count": current_active_refs},
                            )

                            if current_active_refs >= 5:
                                await unlock_skin(bot.api, referrer_id, "fluffy")
                # --------------

                from modules.keyboards import after_pdf_kb

                if target_section == "card_of_day":
                    kb = Keyboard(inline=True)
                    kb.add(
                        Callback(
                            "📜 ПОЛНЫЙ PDF-ОТЧЕТ",
                            payload={
                                "cmd": "gen_pdf",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.POSITIVE,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "⭐️ Оценить прогноз",
                            payload={
                                "cmd": "show_rating",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "🔮 ГЛУБОКИЙ РАЗБОР (-50%)",
                            {
                                "cmd": "confirm_buy",
                                "type": "service",
                                "key": "oracle_upsell",
                            },
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb_str = kb.get_json()
                elif target_section == "synastry":
                    kb = Keyboard(inline=True)
                    kb.add(
                        Callback(
                            "📜 ПОЛНЫЙ PDF-ОТЧЕТ",
                            payload={
                                "cmd": "gen_pdf",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.POSITIVE,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "⭐️ Оценить прогноз",
                            payload={
                                "cmd": "show_rating",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "❤️ ЕЩЕ ОДИН РАСЧЕТ",
                            payload={"cmd": "use_section", "key": "synastry"},
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    # Аккуратный upsell после услуги (решение владельца 2026-12):
                    # один релевантный следующий раздел, без скидок и давления
                    kb.row()
                    kb.add(
                        Callback(
                            "🔮 Следующий шаг: Хиромантия",
                            {
                                "cmd": "confirm_buy",
                                "type": "service",
                                "key": "palmistry",
                            },
                        ),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb.row()
                    kb.add(
                        Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb_str = kb.get_json()
                elif target_section == "palmistry":
                    kb = Keyboard(inline=True)
                    kb.add(
                        Callback(
                            "📜 ПОЛНЫЙ PDF-ОТЧЕТ",
                            payload={
                                "cmd": "gen_pdf",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.POSITIVE,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "⭐️ Оценить прогноз",
                            payload={
                                "cmd": "show_rating",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "✨ НОВЫЙ АНАЛИЗ",
                            payload={"cmd": "use_section", "key": "palmistry"},
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "📖 ГРИМУАР",
                            payload={"cmd": "profile_action", "action": "grimoire"},
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    # Аккуратный upsell: после хиромантии - сонник как следующий разбор
                    kb.row()
                    kb.add(
                        Callback(
                            "🌙 Следующий шаг: Сонник",
                            {
                                "cmd": "confirm_buy",
                                "type": "service",
                                "key": "dream",
                            },
                        ),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb.row()
                    kb.add(
                        Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb_str = kb.get_json()
                elif target_section == "dream":
                    kb = Keyboard(inline=True)
                    kb.add(
                        Callback(
                            "⭐️ Оценить прогноз",
                            payload={
                                "cmd": "show_rating",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "🌙 НОВЫЙ СОН",
                            payload={"cmd": "use_section", "key": "dream"},
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "📖 ГРИМУАР",
                            payload={"cmd": "profile_action", "action": "grimoire"},
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    # Аккуратный upsell: после сна - вопрос Оракулу
                    kb.row()
                    kb.add(
                        Callback(
                            "🔮 Следующий шаг: Оракул",
                            {
                                "cmd": "confirm_buy",
                                "type": "service",
                                "key": "oracle",
                            },
                        ),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb.row()
                    kb.add(
                        Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb_str = kb.get_json()
                elif target_section in [
                    "oculomancy",
                    "sigil",
                    "karma",
                    "totem",
                    "astro_geo",
                    "alchemist",
                    "egyptian_oracle",
                    "shadow_oracle",
                    "chrono",
                    "charoslov",
                ]:
                    kb = Keyboard(inline=True)
                    kb.add(
                        Callback(
                            "📜 ПОЛНЫЙ PDF-ОТЧЕТ",
                            payload={
                                "cmd": "gen_pdf",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.POSITIVE,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "⭐️ Оценить прогноз",
                            payload={
                                "cmd": "show_rating",
                                "section": target_section,
                                "card": card_id,
                            },
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    kb.row()
                    kb.add(
                        Callback(
                            "✨ Тайные Искусства", payload={"cmd": "secret_arts_menu"}
                        ),
                        color=KeyboardButtonColor.PRIMARY,
                    )
                    # Аккуратный upsell: после тайных искусств - вопрос Оракулу
                    kb.row()
                    kb.add(
                        Callback(
                            "🔮 Следующий шаг: Оракул",
                            {
                                "cmd": "confirm_buy",
                                "type": "service",
                                "key": "oracle",
                            },
                        ),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb.row()
                    kb.add(
                        Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                        color=KeyboardButtonColor.SECONDARY,
                    )
                    kb_str = kb.get_json()
                else:
                    kb_str = after_pdf_kb(target_section, card_id)

                if target_section == "dream":
                    # Автоматическая генерация PDF для сонника
                    async def auto_gen_pdf_task(
                        v_id, p_id, txt, s_name, u_n, b_i, char_n
                    ):
                        # FIX (аудит 2026-11-10): tempdir вместо CWD (эфемерный/read-only FS Render)
                        pdf_name = os.path.join(tempfile.gettempdir(), f"report_{v_id}_{s_name}.pdf")
                        from modules.utils import (
                            generate_premium_pdf,
                            upload_pdf_to_vk,
                            pdf_semaphore,
                        )
                        import os

                        async with pdf_semaphore:
                            success = await asyncio.to_thread(
                                generate_premium_pdf,
                                user_name=u_n,
                                birth_info=b_i,
                                section_name="СОННИК",
                                section_key="dream",
                                text_content=txt,
                                output_filename=pdf_name,
                                card_id="uslugi/dream",
                                current_date=datetime.datetime.now().strftime(
                                    "%d.%m.%Y"
                                ),
                                character_name=char_n,
                            )
                        if success and os.path.exists(pdf_name):
                            doc = await upload_pdf_to_vk(
                                bot.api,
                                filepath=pdf_name,
                                title=f"{s_name}.pdf",
                                peer_id=p_id,
                            )
                            if doc:
                                await bot.api.messages.send(
                                    peer_id=p_id,
                                    message="Твой PDF-отчет по сну готов:",
                                    attachment=doc,
                                    random_id=random.getrandbits(63),
                                )

                    from modules.utils.consts import SKIN_DISPLAY_NAMES

                    char_name = SKIN_DISPLAY_NAMES.get(active_skin, "Проводник")
                    b_info = f"{birth_data.get('date')} {birth_data.get('time')} {birth_data.get('city')}"
                    asyncio.create_task(
                        auto_gen_pdf_task(
                            vk_id,
                            peer_id,
                            display_text,
                            "dream",
                            u_name,
                            b_info,
                            char_name,
                        )
                    )

                if isinstance(res_data, dict):
                    # В чат выводим сокращенную версию: Текст + Уровень активации + Аффирмации
                    # Остальное (Прогноз на 30 дней, Факты и т.д.) остается только в PDF
                    is_classic_taro = (
                        "tarot_arcana_analysis" in res_data or "text" in res_data
                    )

                    if is_classic_taro:
                        chat_text = full_reading_text

                        act_lvl = res_data.get("activation_level")
                        if act_lvl:
                            chat_text += f"\n\n⚡ УРОВЕНЬ АКТИВАЦИИ: {act_lvl}%"
                            if res_data.get("activation_comment"):
                                chat_text += f"\n{res_data.get('activation_comment')}"

                        affirmations = res_data.get("affirmations")
                        if affirmations:
                            if isinstance(affirmations, list):
                                affirmations_list = [f"- {a}" for a in affirmations]
                                affirmations_text = "\n".join(affirmations_list)
                            else:
                                affirmations_text = str(affirmations)
                            chat_text += f"\n\nТвои аффирмации:\n{affirmations_text}"

                        chat_text += "\n\n------------------\n✨ Твой сакральный отчет со всеми деталями, кодами и картой энергии готов к загрузке. Нажми на кнопку ниже, чтобы сохранить это знание навсегда."
                        display_text = chat_text
                    else:
                        chat_text = full_reading_text
                        chat_text += "\n\n------------------\n✨ Твой сакральный отчет со всеми деталями, геометриями и ритуалами готов к загрузке. Нажми на кнопку ниже, чтобы сохранить это знание навсегда."
                        display_text = chat_text

                # Финальная очистка от возможных остатков JSON-разметки если что-то пошло не так
                if display_text.strip().startswith("{") or '"text":' in display_text:
                    display_text = re.sub(
                        r'\{.*"text":\s*', "", display_text, flags=re.DOTALL
                    )
                    display_text = re.sub(
                        r'",\s*"shadow_side".*', "", display_text, flags=re.DOTALL
                    )
                    display_text = display_text.strip('"').strip()

                typing_msg_id = await stop_dynamic_typing(peer_id)

                # Сохраняем "шапку" с картой, если это был ghost-процесс
                header = ""
                if card_data:
                    header = f"🃏 {card_data.get('name')} — {card_data.get('subtitle')}\n------------------\n\n"

                # Загружаем Pillow-изображения сигила или глаза для отправки в ВК чат
                attachment = None
                if (
                    target_section == "sigil"
                    and sigil_img_path
                    and os.path.exists(sigil_img_path)
                ):
                    from modules.utils import upload_local_photo

                    attachment = await upload_local_photo(
                        bot.api, f"sigil_{vk_id}.jpeg", peer_id=peer_id
                    )
                    if attachment:
                        try:
                            os.remove(sigil_img_path)
                            logger.info(
                                f"Removed temp sigil path immediately after upload: {sigil_img_path}"
                            )
                        except Exception as e:
                            logger.error(f"Error removing sigil image immediately: {e}")
                elif (
                    target_section == "oculomancy"
                    and eye_img_path
                    and os.path.exists(eye_img_path)
                ):
                    from modules.utils import upload_local_photo

                    attachment = await upload_local_photo(
                        bot.api, f"eye_{vk_id}.jpeg", peer_id=peer_id
                    )
                    if attachment:
                        try:
                            os.remove(eye_img_path)
                            logger.info(
                                f"Removed temp eye path immediately after upload: {eye_img_path}"
                            )
                        except Exception as e:
                            logger.error(f"Error removing eye image immediately: {e}")

                # Если conversation_message_id был передан (регистрация), используем его как CMID.
                # Если нет (расклад), используем ID сообщения динамического тайпинга как MID.
                if conversation_message_id:
                    conversation_message_id = await ghost_edit(
                        bot.api,
                        peer_id,
                        header + display_text,
                        conversation_message_id=conversation_message_id,
                        keyboard=kb_str,
                        attachment=attachment,
                    )
                else:
                    await ghost_edit(
                        bot.api,
                        peer_id,
                        header + display_text,
                        message_id=typing_msg_id,
                        keyboard=kb_str,
                        attachment=attachment,
                    )
            else:
                await handle_generation_failure(
                    vk_id,
                    peer_id,
                    target_section,
                    conversation_message_id=conversation_message_id,
                    partner_name=partner_name,
                    partner_date=partner_date,
                    card_id=card_id,
                )
        finally:
            await stop_dynamic_typing(peer_id)
            # Принудительно очищаем временные файлы с диска в блоке finally
            if sigil_img_path and os.path.exists(sigil_img_path):
                try:
                    os.remove(sigil_img_path)
                except Exception as ex:
                    logger.error(f"Error removing temp sigil file in finally: {ex}")
            if eye_img_path and os.path.exists(eye_img_path):
                try:
                    os.remove(eye_img_path)
                except Exception as ex:
                    logger.error(f"Error removing temp eye file in finally: {ex}")
    except Exception as e:
        await stop_dynamic_typing(peer_id)
        logger.error(f"Ошибка: {str(e)}")
        await handle_generation_failure(
            vk_id,
            peer_id,
            target_section,
            conversation_message_id=conversation_message_id,
            partner_name=partner_name,
            partner_date=partner_date,
            card_id=card_id,
        )
    finally:
        await release_lock(lock_key)


async def handle_generation_failure(
    vk_id: int,
    peer_id: int,
    target_section: str,
    conversation_message_id: int = None,
    partner_name: str = "",
    partner_date: str = "",
    card_id: str = "",
):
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
        "micro_insight": 100,
        "oracle_upsell": 250,
        "destiny_card": 1500,
        "destiny_card_update": 1000,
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
    price_of_service = prices.get(target_section, 0)
    # VIP-адепты платят тарифом, а не за каждый разбор: рефанд по прайсу
    # для них был фармом энергии через провокацию сбоев (аудит 2026-11)
    refund_done = False
    if price_of_service > 0:
        user_for_refund = await get_user(vk_id)
        from modules.utils.logic import is_vip_unlimited

        if not (user_for_refund and is_vip_unlimited(user_for_refund)):
            # FIX (аудит 2026-11-10): рефанд только при факте оплаты в ЭТОМ запуске
            # (ключ paid_run ставится при успешном списании в callbacks.buy и гасится
            # после возврата). Раньше рефанд по прайсу начислялся при любом сбое -
            # старые кнопки и провокация сбоев давали +прайс энергии бесплатно.
            # Дополнительно гасим старый NX-флаг: одноразовость теперь даёт paid_run
            from cache import redis_client

            paid_run_key = f"paid_run:{vk_id}:{target_section}"
            try:
                paid_now = await redis_client.get(paid_run_key)
            except Exception:
                paid_now = None
            if paid_now:
                refund_flag = await redis_client.set(
                    f"gen_refund:{vk_id}:{target_section}", "1", ex=3600, nx=True
                )
                if refund_flag:
                    from database.users import add_energy

                    # Возвращаем фактически уплаченное (paid_run хранит сумму):
                    # oracle_upsell платил 250 при цене oracle 500 в таблице выше.
                    # Легаси-значение "1" (ключи, поставленные до фикса) = цена секции.
                    try:
                        _paid_amount = int(paid_now)
                    except (TypeError, ValueError):
                        _paid_amount = 0
                    refund_amount = _paid_amount if _paid_amount > 1 else price_of_service
                    await add_energy(vk_id, refund_amount)
                    try:
                        await redis_client.delete(paid_run_key)
                    except Exception:
                        pass
                    refund_done = True

    if refund_done:
        # QA 2026-12: покупка отменена рефандом - гасим флаг раздела, иначе
        # кнопка повтора бесплатно проходила гейт execute_generation
        try:
            _fresh = await get_user(vk_id)
            if _fresh:
                _purchased = dict(_fresh.get("purchased_sections") or {})
                if _purchased.get(target_section):
                    _purchased[target_section] = False
                    await update_user(vk_id, {"purchased_sections": _purchased})
        except Exception as _clear_err:
            logger.warning(f"Refund flag clear failed for {vk_id}:{target_section}: {_clear_err}")
        msg = "🛑 ПОТОКИ КОСМОСА ПЕРЕГРУЖЕНЫ\n\nЗвезды скрылись за облаками матрицы. Энергия возвращена на баланс. Запусти услугу заново из меню."
    else:
        msg = "🛑 ПОТОКИ КОСМОСА ПЕРЕГРУЖЕНЫ\n\nЗвезды скрылись за облаками матрицы. Повтори попытку через минуту - твоя покупка сохранена."

    await stop_dynamic_typing(peer_id)

    from modules.keyboards import vertical_kb

    # Кнопка повтора с сохранением контекста
    retry_payload = {
        "cmd": "retry_generation",
        "section": target_section,
        "p_name": partner_name,
        "p_date": partner_date,
        "c_id": card_id,
    }

    kb = vertical_kb(
        [],
        nav_buttons=[
            ("🔄 Повторить попытку", retry_payload, KeyboardButtonColor.POSITIVE),
            ("🏠 В МЕНЮ", "main_menu", KeyboardButtonColor.SECONDARY),
        ],
    )

    await ghost_edit(
        bot.api,
        peer_id,
        msg,
        conversation_message_id=conversation_message_id,
        keyboard=kb,
    )
