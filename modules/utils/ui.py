import json
from modules.utils.consts import (
    THEATRICAL_PHRASES, _typing_tasks, _typing_msg_ids
)
from loguru import logger
import random
import asyncio
from cache import redis_client

def vk_error_code(e: Exception) -> int | None:
    """Достает числовой код ошибки VK API (vkbottle дает .code у VKAPIError).

    Раньше flood-control определялся подстрокой '9' в str(e) - совпадало
    с любым кодом, содержащим девятку (911 Invalid keyboard, 901, 19...).
    """
    code = getattr(e, "code", None)
    if isinstance(code, int):
        return code
    return None

def extract_msg_id(resp) -> int | None:
    """Извлекает целочисленный ID сообщения из различных форматов ответа VK API"""
    if resp is None:
        return None
    if isinstance(resp, int):
        return resp
    if isinstance(resp, list) and resp:
        # Для peer_ids может вернуться список объектов
        first = resp[0]
        if isinstance(first, dict):
            return first.get("conversation_message_id") or first.get("message_id") or first.get("id")
        return extract_msg_id(first)
    if isinstance(resp, dict):
        # Если ответ обернут в 'response'
        if "response" in resp:
            return extract_msg_id(resp["response"])
        return resp.get("conversation_message_id") or resp.get("message_id") or resp.get("id")
    if isinstance(resp, str):
        # Попытка парсинга строки типа "conversation_message_id=8430 ..."
        if "conversation_message_id=" in resp:
            try:
                return int(resp.split("conversation_message_id=")[1].split()[0])
            except ValueError: pass
        if "message_id=" in resp:
            try:
                return int(resp.split("message_id=")[1].split()[0])
            except ValueError: pass
        try:
            return int(resp)
        except ValueError: pass
    return None

async def delete_bot_message(bot_api, peer_id: int, cmid: int = None, mid: int = None):
    """Безопасное удаление сообщения бота"""
    try:
        # Санитизация ID
        cmid = extract_msg_id(cmid)
        mid = extract_msg_id(mid)

        if cmid:
            await bot_api.messages.delete(peer_id=peer_id, conversation_message_ids=[cmid], delete_for_all=True)
        elif mid:
            await bot_api.messages.delete(peer_id=peer_id, message_ids=[mid], delete_for_all=True)
    except Exception as e:
        # Игнорируем ошибки, если сообщение уже удалено или не найдено
        if vk_error_code(e) in (15, 3) or "Access denied" in str(e):
            return
        logger.debug(f"Failed to delete message: {e}")

_local_last_bot_msg: dict[int, int] = {}


async def get_last_bot_msg(peer_id: int) -> int | None:
    """Получает CMID последнего сообщения бота: сначала локальный RAM кэш (0мс), затем Redis"""
    if peer_id in _local_last_bot_msg:
        return _local_last_bot_msg[peer_id]

    try:
        res = await redis_client.get(f"last_bot_msg:{peer_id}")
        if not res:
            return None
        if isinstance(res, bytes):
            res = res.decode('utf-8')
        cmid = extract_msg_id(res)
        if cmid:
            _local_last_bot_msg[peer_id] = cmid
        return cmid
    except Exception:
        return None


async def set_last_bot_msg(peer_id: int, cmid: int):
    """Запоминает CMID последнего сообщения бота в RAM и неблокирующе в фоне в Redis"""
    clean_id = extract_msg_id(cmid)
    if clean_id:
        if len(_local_last_bot_msg) > 5000:
            _local_last_bot_msg.clear()
        _local_last_bot_msg[peer_id] = clean_id

        async def _save_bg():
            try:
                await redis_client.set(f"last_bot_msg:{peer_id}", str(clean_id), ex=86400)
            except Exception:
                pass

        asyncio.create_task(_save_bg())

async def ghost_edit(
    bot_api,
    peer_id: int,
    message: str,
    conversation_message_id: int = None,
    message_id: int = None,
    keyboard: str = None,
    attachment: str = None,
    delete_last: bool = False,
    **kwargs
):
    if isinstance(keyboard, dict):
        keyboard = json.dumps(keyboard, ensure_ascii=False)

    # Если просят удалить последнее сообщение перед отправкой нового
    if delete_last and not conversation_message_id and not message_id:
        last_mid = await get_last_bot_msg(peer_id)
        if last_mid:
            await delete_bot_message(bot_api, peer_id, mid=last_mid)

    try:
        if conversation_message_id:
            try:
                await bot_api.messages.edit(
                    peer_id=peer_id,
                    message=message,
                    conversation_message_id=conversation_message_id,
                    keyboard=keyboard,
                    attachment=attachment,
                    **kwargs
                )
                await set_last_bot_msg(peer_id, conversation_message_id)
                return conversation_message_id
            except Exception as e:
                # Flood control (error 9)
                if vk_error_code(e) == 9 or "Flood control" in str(e):
                    logger.warning(f"Flood control (CMID={conversation_message_id}), waiting 1.5s...")
                    await asyncio.sleep(1.5)
                    # Повторная попытка после паузы
                    await bot_api.messages.edit(
                        peer_id=peer_id,
                        message=message,
                        conversation_message_id=conversation_message_id,
                        keyboard=keyboard,
                        attachment=attachment,
                        **kwargs
                    )
                    return conversation_message_id

                # Если ошибка 15 (Access Denied) при использовании CMID, пробуем как message_id
                if vk_error_code(e) == 15 or "Access denied" in str(e):
                    await bot_api.messages.edit(
                        peer_id=peer_id,
                        message=message,
                        message_id=conversation_message_id,
                        keyboard=keyboard,
                        attachment=attachment,
                        **kwargs
                    )
                    return conversation_message_id
                raise e
        elif message_id:
            try:
                await bot_api.messages.edit(
                    peer_id=peer_id,
                    message=message,
                    message_id=message_id,
                    keyboard=keyboard,
                    attachment=attachment,
                    **kwargs
                )
                return message_id
            except Exception as e:
                if vk_error_code(e) == 9 or "Flood control" in str(e):
                    logger.warning(f"Flood control (MID={message_id}), waiting 1.5s...")
                    await asyncio.sleep(1.5)
                    # Повторная попытка
                    await bot_api.messages.edit(
                        peer_id=peer_id,
                        message=message,
                        message_id=message_id,
                        keyboard=keyboard,
                        attachment=attachment,
                        **kwargs
                    )
                    return message_id
                raise e
    except Exception as e:
        # Если это ошибка 911 (Invalid keyboard) - мы не можем её восстановить редактированием,
        # но мы можем попробовать отправить новое сообщение с исправленной клавиатурой (если она исправлена в коде)
        # Или просто залоггировать, что клавиатура всё еще битая.
        logger.warning(f"Ghost edit failed (peer_id={peer_id}): {e}")

        # Пробуем удалить старое сообщение обоими способами перед отправкой нового
        try:
            if conversation_message_id:
                await delete_bot_message(bot_api, peer_id, cmid=conversation_message_id)
                await delete_bot_message(bot_api, peer_id, mid=conversation_message_id)
            elif message_id:
                await delete_bot_message(bot_api, peer_id, mid=message_id)
        except Exception as del_err:
            logger.debug(f"Recovery delete failed: {del_err}")

    # Если редактирование не удалось или не запрашивалось, отправляем новое сообщение
    try:
        resp = await bot_api.messages.send(
            peer_id=peer_id,
            message=message,
            keyboard=keyboard,
            attachment=attachment,
            random_id=random.getrandbits(63),
            **kwargs
        )

        clean_resp_id = extract_msg_id(resp)
        if clean_resp_id:
            await set_last_bot_msg(peer_id, clean_resp_id)

        # Обновляем глобальный кэш тайпинга, если это было сообщение тайпинга
        if peer_id in _typing_msg_ids:
            _typing_msg_ids[peer_id] = clean_resp_id or resp

        return clean_resp_id or resp
    except Exception as send_err:
        logger.error(f"Ghost recovery send failed (peer_id={peer_id}): {send_err}")
        raise send_err

async def send_temp_message(bot_api, peer_id: int, message: str, delay: int = 5, **kwargs):
    """Отправляет временное сообщение, которое удаляется через delay секунд"""
    try:
        mid = await bot_api.messages.send(peer_id=peer_id, message=message, random_id=random.getrandbits(63), **kwargs)

        async def _delete_after():
            await asyncio.sleep(delay)
            # В VK для удаления своего сообщения в ЛС часто нужны message_ids (mid)
            # а в беседах можно и CMID. Попробуем оба варианта через общую функцию.
            await delete_bot_message(bot_api, peer_id, mid=mid)

        asyncio.create_task(_delete_after())
        return mid
    except Exception as e:
        logger.error(f"Failed to send temp message: {e}")
        return None

async def stop_dynamic_typing(peer_id: int) -> int | None:
    msg_id = _typing_msg_ids.pop(peer_id, None)
    if peer_id in _typing_tasks:
        task = _typing_tasks.pop(peer_id)
        if not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            except Exception:
                pass

    # Если мы остановили тайпинг, но ID сообщения все еще оставался в кэше (т.е. его никто не перезаписал),
    # значит произошла ошибка или ранний выход. Чтобы "призрачная фразочка" не висела на экране,
    # мы безопасно удаляем это временное сообщение.
    if msg_id:
        try:
            from modules.bot_init import bot
            await delete_bot_message(bot.api, peer_id, mid=msg_id, cmid=msg_id)
        except Exception:
            pass

    return msg_id

_TYPING_PERMISSION_ERRORS = (7, 900, 901, 902)
MAX_TYPING_DURATION = 90.0


async def start_dynamic_typing(bot_api, peer_id: int, conversation_message_id: int = None) -> asyncio.Task:
    await stop_dynamic_typing(peer_id)

    async def _typing_loop():
        nonlocal conversation_message_id
        last_phrase = None
        msg_id = None
        if conversation_message_id:
            msg_id = conversation_message_id
        fallback_sends = 0
        started_at = asyncio.get_running_loop().time()

        try:
            while True:
                if asyncio.get_running_loop().time() - started_at >= MAX_TYPING_DURATION:
                    logger.warning(f"Typing loop reached max duration ({MAX_TYPING_DURATION}s) for {peer_id}, stopping")
                    break
                try:
                    available_phrases = [p for p in THEATRICAL_PHRASES if p != last_phrase]
                    phrase = random.choice(available_phrases) if available_phrases else random.choice(THEATRICAL_PHRASES)
                    last_phrase = phrase

                    if msg_id is None:
                        resp = await bot_api.messages.send(peer_id=peer_id, message=phrase, random_id=random.getrandbits(63))
                        msg_id = extract_msg_id(resp) or resp

                        _typing_msg_ids[peer_id] = msg_id
                        await set_last_bot_msg(peer_id, msg_id)
                    else:
                        try:
                            await asyncio.sleep(0.4) # Задержка перед edit в цикле

                            # Чистим ID перед использованием
                            clean_mid = extract_msg_id(msg_id)
                            if clean_mid is None:
                                logger.debug(f"Typing edit skipped for {peer_id}: empty msg_id")
                                break

                            # Если мы редактируем существующее сообщение по CMID
                            if conversation_message_id and clean_mid == conversation_message_id:
                                await bot_api.messages.edit(peer_id=peer_id, message=phrase, conversation_message_id=clean_mid)
                            else:
                                # Иначе по MID (message_id)
                                await bot_api.messages.edit(peer_id=peer_id, message=phrase, message_id=clean_mid)

                            await set_last_bot_msg(peer_id, clean_mid)
                        except Exception as edit_err:
                            err_code = vk_error_code(edit_err)
                            if err_code in _TYPING_PERMISSION_ERRORS:
                                logger.info(f"Typing stopped for {peer_id}: permission error {err_code}")
                                break
                            if err_code == 9 or "Flood control" in str(edit_err):
                                logger.warning(f"Flood control in _typing_loop for {peer_id}, waiting 2s...")
                                await asyncio.sleep(2.0)
                                await asyncio.sleep(4)
                                continue
                            if fallback_sends >= 1:
                                logger.debug(f"Typing edit failed repeatedly for {peer_id}, stopping: {edit_err}")
                                break
                            # Если не удалось отредактировать (например, сообщение удалено), шлем новое (не более 1 раза)
                            fallback_sends += 1
                            logger.debug(f"Typing edit failed for {peer_id}, sending new: {edit_err}")
                            resp = await bot_api.messages.send(peer_id=peer_id, message=phrase, random_id=random.getrandbits(63))
                            msg_id = extract_msg_id(resp) or resp
                            conversation_message_id = None

                            _typing_msg_ids[peer_id] = msg_id
                            await set_last_bot_msg(peer_id, msg_id)

                    await bot_api.messages.set_activity(peer_id=peer_id, type="typing")
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    if vk_error_code(e) in _TYPING_PERMISSION_ERRORS:
                        logger.info(f"Typing stopped for {peer_id}: {e}")
                        break
                    logger.debug(f"Typing error: {e}")
                await asyncio.sleep(4)
        finally:
            if peer_id in _typing_tasks and _typing_tasks[peer_id] == asyncio.current_task():
                _typing_tasks.pop(peer_id, None)

    task = asyncio.create_task(_typing_loop())
    _typing_tasks[peer_id] = task
    return task


async def safe_edit(
    peer_id,
    message,
    conversation_message_id=None,
    keyboard=None,
    attachment=None,
    **kwargs,
):
    """Обертка для безопасного редактирования с защитой от Flood Control.

    Каноническая реализация: spreads_logic.py и новые модули импортируют
    отсюда (версия в callbacks.py идентична и оставлена для совместимости).
    """
    from modules.bot_init import bot

    await ghost_edit(
        bot.api,
        peer_id=peer_id,
        message=message,
        conversation_message_id=conversation_message_id,
        keyboard=keyboard,
        attachment=attachment,
        **kwargs,
    )
