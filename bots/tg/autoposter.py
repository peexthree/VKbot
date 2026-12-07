"""Автопостинг ежедневных эзотерических публикаций в Telegram-канал АНТИ-ТАР."""

import datetime
import html
import os
import random
from typing import Optional

from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.types import FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from apscheduler.triggers.cron import CronTrigger
from loguru import logger

from ai.logic import filter_forbidden_content, generate_text
from bots.tg.ui import resolve_asset_path

_AUTOPOST_ASSETS = (
    "main_menu.jpeg",
    "tarot_cat.jpg",
    "cardofday.jpeg",
    "grimoire.jpeg",
    "tarot_future.jpg",
    "ANTITARO.jpeg",
)

_FALLBACK_POST = (
    "Сегодня карты советуют замедлиться и прислушаться к тихим знакам пространства. "
    "То, что кажется случайным совпадением, на деле складывается в точный узор твоего пути. "
    "Задай Оракулу волнующий вопрос — ответ уже ждёт за порогом."
)


def _build_channel_keyboard() -> Optional[InlineKeyboardMarkup]:
    """Создаёт inline-клавиатуру со ссылкой на бота, если задан TG_BOT_USERNAME."""
    bot_username = os.getenv("TG_BOT_USERNAME", "").strip().lstrip("@")
    if not bot_username:
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔮 Открыть Оракула",
                    url=f"https://t.me/{bot_username}",
                )
            ]
        ]
    )


def _pick_random_photo() -> Optional[str]:
    """Выбирает случайную атмосферную иллюстрацию из cards/uslugi/."""
    candidates = list(_AUTOPOST_ASSETS)
    random.shuffle(candidates)
    for asset in candidates:
        resolved = resolve_asset_path(asset)
        if resolved:
            return resolved
    return None


async def _generate_daily_post() -> str:
    """Генерирует короткий атмосферный ежедневный пост про Таро и эзотерику."""
    prompt = (
        "Напиши короткий, атмосферный ежедневный пост для эзотерического Telegram-канала про Таро, "
        "энергию дня и знаки судьбы (3-5 предложений, до 600 символов). "
        "Глубокий, поэтичный, но ясный тон без воды и без markdown-звёздочек. "
        "В конце мягко пригласи читателя заглянуть к Оракулу за личным раскладом."
    )
    try:
        text = await generate_text(prompt=prompt, skin="olesya", is_background=True)
    except Exception as e:
        logger.warning(f"TG autoposter: generate_text failed: {e}")
        text = None

    if not text or text == "ERROR_RPM_LIMIT":
        return _FALLBACK_POST

    cleaned = filter_forbidden_content(text).strip()
    return cleaned or _FALLBACK_POST


async def post_to_tg_channel(bot: Bot) -> bool:
    """Публикует ежедневный эзотерический пост в Telegram-канал TG_CHANNEL_ID."""
    channel_id_raw = os.getenv("TG_CHANNEL_ID", "").strip()
    if not channel_id_raw:
        return False

    chat_id: int | str = (
        int(channel_id_raw) if channel_id_raw.lstrip("-").isdigit() else channel_id_raw
    )

    post_body = await _generate_daily_post()
    msg_text = f"✨ <b>Энергия дня — АНТИ-ТАР</b>\n\n{html.escape(post_body)}"
    reply_markup = _build_channel_keyboard()
    photo_path = _pick_random_photo()

    try:
        if photo_path and len(msg_text) <= 1000:
            await bot.send_photo(
                chat_id=chat_id,
                photo=FSInputFile(photo_path),
                caption=msg_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.HTML,
            )
        else:
            await bot.send_message(
                chat_id=chat_id,
                text=msg_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.HTML,
            )
        logger.info(f"TG autoposter: daily post published to {channel_id_raw}")
        return True
    except Exception as e:
        logger.error(f"TG autoposter: failed to publish to {channel_id_raw}: {e}")
        return False


async def publish_custom_to_tg_channel(
    bot: Bot,
    text: str = "",
    photo_file_id: Optional[str] = None,
    parse_mode: Optional[ParseMode] = ParseMode.HTML,
) -> bool:
    """Публикует произвольный пост (текст или фото+подпись) в Telegram-канал с кнопкой бота."""
    channel_id_raw = os.getenv("TG_CHANNEL_ID", "").strip()
    if not channel_id_raw:
        return False

    chat_id: int | str = (
        int(channel_id_raw) if channel_id_raw.lstrip("-").isdigit() else channel_id_raw
    )
    reply_markup = _build_channel_keyboard()

    try:
        if photo_file_id:
            await bot.send_photo(
                chat_id=chat_id,
                photo=photo_file_id,
                caption=text or None,
                reply_markup=reply_markup,
                parse_mode=parse_mode if text else None,
            )
        else:
            await bot.send_message(
                chat_id=chat_id,
                text=text,
                reply_markup=reply_markup,
                parse_mode=parse_mode,
            )
        logger.info(f"TG autoposter: custom post published to {channel_id_raw}")
        return True
    except Exception as e:
        logger.error(f"TG autoposter: failed to publish custom post to {channel_id_raw}: {e}")
        return False


def register_autoposter_job(scheduler, bot: Bot) -> None:
    """Регистрирует ежедневный крон-автопостинг в канал на 12:00 MSK (09:00 UTC)."""
    scheduler.add_job(
        post_to_tg_channel,
        trigger=CronTrigger(hour=9, minute=0, timezone=datetime.timezone.utc),
        args=[bot],
        id="tg_channel_autopost",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    logger.info("TG autoposter job registered (daily at 09:00 UTC / 12:00 MSK)")
