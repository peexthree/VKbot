"""UI-утилиты Telegram-бота: «Призрачный интерфейс» (ghost_edit) и кеш file_id."""

import asyncio
import os
from typing import Optional

from aiogram import Bot
from aiogram.enums import ChatAction, ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InputMediaPhoto, Message
from loguru import logger

from cache import get_tg_file_id, platform_key, redis_client, set_tg_file_id

_last_msg_l1: dict[int, int] = {}


async def get_last_bot_msg_id(tg_id: int) -> Optional[int]:
    """Возвращает ID последнего интерфейсного сообщения бота в чате с пользователем."""
    if tg_id in _last_msg_l1:
        return _last_msg_l1[tg_id]
    try:
        val = await redis_client.get(f"tg:last_msg:{tg_id}")
        if val:
            if isinstance(val, bytes):
                val = val.decode("utf-8")
            msg_id = int(val)
            _last_msg_l1[tg_id] = msg_id
            return msg_id
    except Exception as e:
        logger.debug(f"Redis get_last_bot_msg_id error ({tg_id}): {e}")
    return None


async def set_last_bot_msg_id(tg_id: int, msg_id: int) -> None:
    """Сохраняет ID последнего интерфейсного сообщения бота."""
    if len(_last_msg_l1) > 5000:
        _last_msg_l1.clear()
    _last_msg_l1[tg_id] = msg_id
    try:
        await redis_client.set(f"tg:last_msg:{tg_id}", str(msg_id), ex=86400 * 7)
    except Exception as e:
        logger.debug(f"Redis set_last_bot_msg_id error ({tg_id}): {e}")


async def start_dynamic_typing(bot: Bot, chat_id: int) -> None:
    """Показывает индикатор «печатает...» перед ответом ИИ."""
    try:
        await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    except Exception:
        pass


def resolve_asset_path(rel_path: Optional[str]) -> Optional[str]:
    """Ищет картинку в корне, cards/ или cards/uslugi/."""
    if not rel_path:
        return None
    norm = rel_path.lstrip("/\\")
    candidates = [
        norm,
        os.path.join("cards", norm),
        os.path.join("cards", "uslugi", norm),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


async def _resolve_photo_input(photo_path: str) -> str | FSInputFile:
    """Возвращает кешированный file_id или FSInputFile для последующего кеширования."""
    asset_key = os.path.normpath(photo_path).replace("\\", "/")
    cached_id = await get_tg_file_id(asset_key)
    if cached_id:
        return cached_id
    return FSInputFile(photo_path)


async def _cache_sent_photo_if_needed(photo_path: Optional[str], sent: Optional[Message]) -> None:
    if not photo_path or not sent or not sent.photo:
        return
    asset_key = os.path.normpath(photo_path).replace("\\", "/")
    largest = sent.photo[-1]
    await set_tg_file_id(asset_key, largest.file_id)


async def ghost_edit(
    bot: Bot,
    chat_id: int,
    text: str,
    *,
    reply_markup: Optional[InlineKeyboardMarkup] = None,
    photo_path: Optional[str] = None,
    message_id: Optional[int] = None,
    parse_mode: str = ParseMode.HTML,
) -> Optional[Message]:
    """Реализует «Призрачный интерфейс» в Telegram:
    - При клике по inline-кнопке (передан message_id) редактирует сообщение на месте.
    - При новом сообщении/команде от пользователя (message_id=None) удаляет старое
      меню бота и отправляет новое внизу чата (чтобы меню не уезжало наверх и
      работало даже после очистки истории чата).
    """
    target_msg_id = message_id
    if target_msg_id is None:
        prev_msg_id = await get_last_bot_msg_id(chat_id)
        if prev_msg_id:
            try:
                await bot.delete_message(chat_id=chat_id, message_id=prev_msg_id)
            except Exception:
                pass

    for attempt in range(2):
        try:
            if target_msg_id:
                try:
                    if photo_path:
                        media_input = await _resolve_photo_input(photo_path)
                        edited = await bot.edit_message_media(
                            chat_id=chat_id,
                            message_id=target_msg_id,
                            media=InputMediaPhoto(media=media_input, caption=text, parse_mode=parse_mode),
                            reply_markup=reply_markup,
                        )
                        if isinstance(edited, Message):
                            await _cache_sent_photo_if_needed(photo_path, edited)
                            await set_last_bot_msg_id(chat_id, edited.message_id)
                            return edited
                        return None
                    else:
                        edited = await bot.edit_message_text(
                            chat_id=chat_id,
                            message_id=target_msg_id,
                            text=text,
                            reply_markup=reply_markup,
                            parse_mode=parse_mode,
                        )
                        if isinstance(edited, Message):
                            await set_last_bot_msg_id(chat_id, edited.message_id)
                            return edited
                        return None
                except TelegramBadRequest as e:
                    err_text = str(e).lower()
                    if "message is not modified" in err_text:
                        return None
                    # Смена типа сообщения (текст <-> фото) или удалённое сообщение:
                    # удаляем старое и отправляем новое
                    logger.debug(f"ghost_edit fallback to new message ({platform_key('tg', chat_id)}): {e}")
                    try:
                        await bot.delete_message(chat_id=chat_id, message_id=target_msg_id)
                    except Exception:
                        pass
                    target_msg_id = None

            if photo_path:
                photo_input = await _resolve_photo_input(photo_path)
                sent = await bot.send_photo(
                    chat_id=chat_id,
                    photo=photo_input,
                    caption=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode,
                )
                await _cache_sent_photo_if_needed(photo_path, sent)
            else:
                sent = await bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    reply_markup=reply_markup,
                    parse_mode=parse_mode,
                )

            await set_last_bot_msg_id(chat_id, sent.message_id)
            return sent

        except TelegramRetryAfter as e:
            if attempt == 0:
                await asyncio.sleep(min(float(e.retry_after) + 0.2, 5.0))
                continue
            logger.warning(f"TelegramRetryAfter exceeded for chat_id={chat_id}")
            return None
        except Exception as e:
            logger.error(f"Ошибка ghost_edit для tg_id={chat_id}: {e}")
            return None

    return None
