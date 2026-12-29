import random
import datetime
import json
from loguru import logger
from vkbottle import Keyboard, Callback, KeyboardButtonColor
from database import get_user, set_user_state
from modules.bot_init import bot
from modules.utils import (
    ghost_edit,
    start_dynamic_typing,
    stop_dynamic_typing,
    upload_local_photo,
    get_last_bot_msg,
    delete_bot_message,
)
from cache import acquire_lock, release_lock


async def card_of_day_logic(
    vk_id: int, peer_id: int, skip_lock: bool = False, **kwargs
):
    if not skip_lock and not await acquire_lock(vk_id):
        return
    try:
        conv_msg_id = kwargs.get("conversation_message_id")

        # Карта дня (Таро) не требует обязательной даты рождения:
        # не тормозим пользователя анкетой и «данными, стёртыми в целях безопасности».
        await start_dynamic_typing(
            bot.api, peer_id, conversation_message_id=conv_msg_id
        )
        user = await get_user(vk_id)
        if not user:
            return

        purchased = user.get("purchased_sections", {})
        last_used_str = purchased.get("card_of_day_last_used")
        if last_used_str:
            last_time = datetime.datetime.fromisoformat(last_used_str)
            if (
                datetime.datetime.now(datetime.timezone.utc) - last_time
            ).total_seconds() < 24 * 3600:
                err_msg = (
                    "Сегодняшнее напутствие уже открыто ✨\n\n"
                    "Возвращайся завтра за новой картой, а если нужен точный ответ прямо сейчас — "
                    "загляни в «Быстрый ответ» или выбери расклад в Услугах."
                )
                kb_cd = Keyboard(inline=True)
                kb_cd.add(
                    Callback("✨ Быстрый ответ (100 ✨)", payload={"cmd": "secret_arts_item", "key": "micro_insight"}),
                    color=KeyboardButtonColor.POSITIVE,
                )
                kb_cd.row()
                kb_cd.add(
                    Callback("🔮 Услуги", payload={"cmd": "services_menu"}),
                    color=KeyboardButtonColor.PRIMARY,
                )
                kb_cd.add(
                    Callback("🏠 В МЕНЮ", payload={"cmd": "main_menu"}),
                    color=KeyboardButtonColor.SECONDARY,
                )
                await stop_dynamic_typing(peer_id)
                if conv_msg_id:
                    await bot.api.messages.edit(
                        peer_id=peer_id,
                        conversation_message_id=conv_msg_id,
                        message=err_msg,
                        keyboard=kb_cd.get_json(),
                    )
                else:
                    await bot.api.messages.send(
                        peer_id=peer_id,
                        message=err_msg,
                        keyboard=kb_cd.get_json(),
                        random_id=random.getrandbits(63),
                    )
                return

        await set_user_state(
            vk_id, json.dumps({"step": "global_cut", "target_section": "card_of_day"})
        )
        kb = Keyboard(inline=True).add(
            Callback("✦ СДВИНУТЬ КОЛОДУ", payload={"cmd": "global_cut", "target": "card_of_day"}),
            color=KeyboardButtonColor.SECONDARY,
        )
        att = await upload_local_photo(
            bot.api, "uslugi/cardofday.jpeg", peer_id=peer_id
        )

        typing_msg_id = await stop_dynamic_typing(peer_id)

        # Если это вызов из текстового хендлера, пытаемся почистить старое
        if not conv_msg_id:
            last_mid = await get_last_bot_msg(vk_id)
            if last_mid:
                await delete_bot_message(bot.api, vk_id, mid=last_mid)

        # Персональный штрих (аудит 2026-11): тег пользователя + сезонный контекст
        from modules.utils.logic import get_safe_tags
        from modules.utils.seasonal import get_seasonal_context

        _tags = get_safe_tags(user)
        personal_line = ""
        if _tags:
            personal_line = (
                f"\n\nЗвезды помнят твой запрос в теме «{random.choice(_tags)}» - "
                "сегодняшняя карта ляжет именно туда."
            )
        _gate = get_seasonal_context()
        if _gate:
            personal_line += f"\n✦ Сегодня {_gate['name']} - врата {_gate['energy']}."

        await ghost_edit(
            bot.api,
            peer_id,
            message="ШАГ 2 ИЗ 3: СИНХРОНИЗАЦИЯ. Жми кнопку ниже." + personal_line,
            conversation_message_id=conv_msg_id,
            message_id=typing_msg_id,
            attachment=att,
            keyboard=kb.get_json(),
        )
    except Exception as e:
        logger.error(f"Ошибка в Карте Дня: {e}")
        err_msg = "Кажется, Вселенная сейчас хранит молчание. Попробуй заглянуть чуть позже ✨"
        if conv_msg_id:
            await bot.api.messages.edit(
                peer_id=peer_id, conversation_message_id=conv_msg_id, message=err_msg
            )
        else:
            await bot.api.messages.send(
                peer_id=peer_id, message=err_msg, random_id=random.getrandbits(63)
            )
    finally:
        await stop_dynamic_typing(peer_id)
        if not skip_lock:
            await release_lock(vk_id)
