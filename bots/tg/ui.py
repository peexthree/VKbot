"""UI-утилиты Telegram-бота: «Призрачный интерфейс» (ghost_edit) и кеш file_id."""

import asyncio
import os
import random
import re
from typing import Optional

from aiogram import Bot
from aiogram.enums import ChatAction, ParseMode
from aiogram.exceptions import TelegramBadRequest, TelegramRetryAfter
from aiogram.types import FSInputFile, InlineKeyboardMarkup, InputMediaAnimation, InputMediaPhoto, Message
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


async def clear_last_bot_msg_id(tg_id: int) -> None:
    """Удаляет ID последнего интерфейсного сообщения бота из L1 и Redis."""
    _last_msg_l1.pop(tg_id, None)
    try:
        await redis_client.delete(f"tg:last_msg:{tg_id}")
    except Exception as e:
        logger.debug(f"Redis clear_last_bot_msg_id error ({tg_id}): {e}")


_HTML_TAG_RE = re.compile(r"<(/?)([a-zA-Z0-9]+)(?:\s[^>]*)?>")
_SUPPORTED_CLOSING_TAGS = {"b", "strong", "i", "em", "u", "ins", "s", "strike", "del", "code", "pre", "a", "blockquote"}


def _safe_truncate_html(text: str, limit: int) -> str:
    """Обрезает HTML-текст до limit символов, не ломая сущности/теги и закрывая открытые теги."""
    if len(text) <= limit:
        return text

    max_cut = max(0, limit - 40)
    cut = text[:max_cut]
    # Не режем внутри незакрытого <...> тега
    last_lt = cut.rfind("<")
    last_gt = cut.rfind(">")
    if last_lt > last_gt:
        cut = cut[:last_lt]
    # Не режем внутри &...; HTML-сущности
    last_amp = cut.rfind("&")
    last_semi = cut.rfind(";")
    if last_amp > last_semi and (len(cut) - last_amp) <= 10:
        cut = cut[:last_amp]

    stack: list[str] = []
    for m in _HTML_TAG_RE.finditer(cut):
        is_close = bool(m.group(1))
        tag = m.group(2).lower()
        if tag not in _SUPPORTED_CLOSING_TAGS:
            continue
        if not is_close:
            stack.append(tag)
        else:
            for idx in range(len(stack) - 1, -1, -1):
                if stack[idx] == tag:
                    stack.pop(idx)
                    break

    closing = "".join(f"</{t}>" for t in reversed(stack))
    result = cut.rstrip() + "…" + closing
    if len(result) > limit:
        # Крайний случай: слишком много открытых тегов — безопасно отдаём plain text
        plain = re.sub(r"<[^>]+>", "", text)
        return plain[: max(1, limit - 1)].rstrip() + "…"
    return result


async def start_dynamic_typing(bot: Bot, chat_id: int) -> None:
    """Показывает индикатор «печатает...» перед ответом ИИ."""
    try:
        await bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
    except Exception:
        pass


def _get_theatrical_phrases() -> list[str]:
    """Безопасно загружает THEATRICAL_PHRASES из consts.py без импорта vkbottle."""
    try:
        from bots.tg.pdf_helper import get_consts_module

        consts_mod = get_consts_module()
        phrases = getattr(consts_mod, "THEATRICAL_PHRASES", None)
        if isinstance(phrases, (list, tuple)) and phrases:
            cleaned = [str(p).strip() for p in phrases if str(p).strip()]
            if cleaned:
                return cleaned
    except Exception as e:
        logger.debug(f"Could not load THEATRICAL_PHRASES: {e}")
    return [
        "Настраиваюсь на поток...",
        "Слушаю шёпот пространства...",
        "Собираю знаки воедино...",
    ]


class TheatricalLoader:
    """Асинхронный контекстный менеджер театрального ожидания ответа ИИ."""

    def __init__(
        self,
        bot: Bot,
        chat_id: int,
        initial_text: str = "🔮 Настраиваюсь на поток...",
        interval: float = 2.5,
    ) -> None:
        self.bot = bot
        self.chat_id = chat_id
        self.initial_text = initial_text
        self.interval = interval
        self._msg: Optional[Message] = None
        self._task: Optional[asyncio.Task[None]] = None

    async def __aenter__(self) -> "TheatricalLoader":
        await start_dynamic_typing(self.bot, self.chat_id)
        try:
            self._msg = await self.bot.send_message(
                chat_id=self.chat_id,
                text=self.initial_text,
            )
        except Exception as e:
            logger.debug(f"TheatricalLoader send_message error ({self.chat_id}): {e}")
            self._msg = None
        self._task = asyncio.create_task(self._rotate_loop())
        return self

    async def _rotate_loop(self) -> None:
        phrases = _get_theatrical_phrases()
        last_text = self.initial_text
        try:
            while True:
                await asyncio.sleep(self.interval)
                await start_dynamic_typing(self.bot, self.chat_id)
                if self._msg is None or not phrases:
                    continue
                candidates = [
                    p
                    for p in phrases
                    if p != last_text and (p if p.startswith("🔮") else f"🔮 {p}") != last_text
                ]
                phrase = random.choice(candidates) if candidates else phrases[0]
                new_text = phrase if phrase.startswith("🔮") else f"🔮 {phrase}"
                last_text = new_text
                try:
                    await self.bot.edit_message_text(
                        chat_id=self.chat_id,
                        message_id=self._msg.message_id,
                        text=new_text,
                    )
                except TelegramRetryAfter as e:
                    await asyncio.sleep(min(float(e.retry_after) + 0.2, 5.0))
                except TelegramBadRequest:
                    pass
                except Exception:
                    pass
        except asyncio.CancelledError:
            return

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
            except Exception:
                pass
        self._task = None
        if self._msg is not None:
            try:
                await self.bot.delete_message(
                    chat_id=self.chat_id,
                    message_id=self._msg.message_id,
                )
            except Exception:
                pass
            self._msg = None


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


def _asset_cache_key(photo_path: str) -> str:
    """Ключ кэша с размером файла: при замене картинки в репо file_id обновляется сам."""
    norm = os.path.normpath(photo_path).replace("\\", "/")
    try:
        return f"{norm}:{os.path.getsize(photo_path)}"
    except OSError:
        return norm


async def _resolve_photo_input(photo_path: str) -> str | FSInputFile:
    """Возвращает кешированный file_id или FSInputFile для последующего кеширования."""
    asset_key = _asset_cache_key(photo_path)
    cached_id = await get_tg_file_id(asset_key)
    if cached_id:
        return cached_id
    return FSInputFile(photo_path)


async def _cache_sent_photo_if_needed(photo_path: Optional[str], sent: Optional[Message]) -> None:
    if not photo_path or not sent or not sent.photo:
        return
    asset_key = _asset_cache_key(photo_path)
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

    max_len = 1020 if photo_path else 4090
    if len(text) > max_len:
        text = _safe_truncate_html(text, max_len) if parse_mode == ParseMode.HTML else (text[: max_len - 1].rstrip() + "…")

    force_fs_photo = False
    for attempt in range(2):
        try:
            if target_msg_id:
                try:
                    if photo_path:
                        is_anim = photo_path.lower().endswith(".mp4")
                        media_input = FSInputFile(photo_path) if force_fs_photo else await _resolve_photo_input(photo_path)
                        media_obj = (
                            InputMediaAnimation(media=media_input, caption=text, parse_mode=parse_mode)
                            if is_anim
                            else InputMediaPhoto(media=media_input, caption=text, parse_mode=parse_mode)
                        )
                        edited = await bot.edit_message_media(
                            chat_id=chat_id,
                            message_id=target_msg_id,
                            media=media_obj,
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
                    if "can't parse entities" in err_text and parse_mode is not None:
                        logger.warning(f"ghost_edit HTML parse failed, falling back to plain text ({platform_key('tg', chat_id)}): {e}")
                        parse_mode = None
                        text = re.sub(r"<[^>]+>", "", text)
                        continue
                    if photo_path and not force_fs_photo and ("wrong file identifier" in err_text or "file reference" in err_text):
                        asset_key = _asset_cache_key(photo_path)
                        await set_tg_file_id(asset_key, "")
                        force_fs_photo = True
                        continue
                    # Смена типа сообщения (текст <-> фото) или удалённое сообщение:
                    # удаляем старое и отправляем новое
                    logger.debug(f"ghost_edit fallback to new message ({platform_key('tg', chat_id)}): {e}")
                    try:
                        await bot.delete_message(chat_id=chat_id, message_id=target_msg_id)
                    except Exception:
                        pass
                    target_msg_id = None

            if photo_path:
                is_anim = photo_path.lower().endswith(".mp4")
                photo_input = FSInputFile(photo_path) if force_fs_photo else await _resolve_photo_input(photo_path)
                if is_anim:
                    sent = await bot.send_animation(
                        chat_id=chat_id,
                        animation=photo_input,
                        caption=text,
                        reply_markup=reply_markup,
                        parse_mode=parse_mode,
                    )
                else:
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
        except TelegramBadRequest as e:
            err_text = str(e).lower()
            if photo_path and not force_fs_photo and ("wrong file identifier" in err_text or "file reference" in err_text) and attempt == 0:
                asset_key = _asset_cache_key(photo_path)
                await set_tg_file_id(asset_key, "")
                force_fs_photo = True
                continue
            if "can't parse entities" in err_text and parse_mode is not None and attempt == 0:
                logger.warning(f"ghost_edit send HTML parse failed, falling back to plain text ({platform_key('tg', chat_id)}): {e}")
                parse_mode = None
                text = re.sub(r"<[^>]+>", "", text)
                continue
            logger.error(f"Ошибка ghost_edit для tg_id={chat_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Ошибка ghost_edit для tg_id={chat_id}: {e}")
            return None

    return None
