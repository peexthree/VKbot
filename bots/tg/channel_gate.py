"""Мягкий гейт подписки на Telegram-канал @antitar_channel.

Первый расклад/действие пользователь проходит свободно (чтобы ощутить магию бота).
Начиная со 2-го действия бот мягко проверяет подписку на канал и предлагает
подписаться + нажать «✅ Проверить подписку».

Если бот ещё не добавлен в администраторы канала или Telegram API недоступен —
гейт работает в режиме fail-open (не блокирует пользователей).
"""

import asyncio
import datetime
import os
import time
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot, F, Router
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, TelegramObject
from loguru import logger

from bots.tg.ui import ghost_edit
from cache import redis_client
from database import add_energy_by_account, get_all_users, update_tg_user

CHANNEL_USERNAME = os.getenv("TG_REQUIRED_CHANNEL", "@antitar_channel").strip()
CHANNEL_URL = f"https://t.me/{CHANNEL_USERNAME.lstrip('@')}"
SUB_GATE_ENABLED = os.getenv("TG_SUB_GATE_ENABLED", "1").strip().lower() not in ("0", "false", "off")
CHANNEL_DAILY_BONUS = int(os.getenv("TG_CHANNEL_DAILY_BONUS", "50"))

# Префиксы callback_data, которые считаются «магическим действием» (расклад / услуга / мистика)
_GATED_CALLBACK_PREFIXES = (
    "tg:card_day",
    "tg:spread_go:",
    "tg:srv_go:",
    "tg:service_go:",
    "tg:mystic:",
    "tg:dream",
    "tg:runes",
    "tg:numerology",
    "tg:matrix",
)

# Локальный кэш подтверждённых подписок (tg_id -> expire_ts), чтобы не дёргать getChatMember каждый клик
_SUB_OK_CACHE: dict[int, float] = {}
_SUB_OK_TTL = 900.0  # 15 минут

router = Router(name="channel_gate")


def _is_admin(tg_id: int) -> bool:
    raw = os.getenv("TG_ADMIN_IDS", "") or os.getenv("TG_ADMIN_ID", "")
    ids = {x.strip() for x in raw.replace(";", ",").split(",") if x.strip()}
    return str(tg_id) in ids


def _sub_gate_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Подписаться на канал АНТИ-ТАР", url=CHANNEL_URL)],
            [InlineKeyboardButton(text="✅ Проверить подписку", callback_data="tg:check_sub")],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


async def is_user_subscribed(bot: Bot, tg_id: int, *, bypass_cache: bool = False) -> bool:
    """Проверяет подписку пользователя на CHANNEL_USERNAME (fail-open при ошибке API)."""
    if not SUB_GATE_ENABLED or not CHANNEL_USERNAME or _is_admin(tg_id):
        return True

    now = time.monotonic()
    if not bypass_cache and _SUB_OK_CACHE.get(tg_id, 0.0) > now:
        return True

    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=tg_id)
        status = str(getattr(member, "status", "") or "").lower()
        # В aiogram 3 status может быть enum ('member', 'administrator', 'creator')
        if "." in status:
            status = status.split(".")[-1]
        if status in ("member", "administrator", "creator"):
            _SUB_OK_CACHE[tg_id] = now + _SUB_OK_TTL
            return True
        return False
    except Exception as exc:
        logger.warning(
            f"[ChannelGate] get_chat_member({CHANNEL_USERNAME}, {tg_id}) failed (fail-open): {exc}"
        )
        return True


async def _get_and_bump_free_action(tg_id: int) -> int:
    """Возвращает число предыдущих действий (0 = первое бесплатное действие без гейта)."""
    key = f"tg:sub_actions:{tg_id}"
    try:
        raw = await redis_client.get(key)
        count = int(raw) if raw is not None else 0
        if count == 0:
            await redis_client.set(key, "1", ex=30 * 86400)
        return count
    except Exception as exc:
        logger.debug(f"[ChannelGate] Redis error for {tg_id}: {exc}")
        return 0  # fail-open


class ChannelSubGateMiddleware(BaseMiddleware):
    """Мягкий гейт подписки на канал перед 2-м и последующими раскладами."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if not SUB_GATE_ENABLED or not isinstance(event, CallbackQuery):
            return await handler(event, data)

        cb_data = event.data or ""
        if not cb_data.startswith(_GATED_CALLBACK_PREFIXES):
            return await handler(event, data)

        user = event.from_user
        bot: Bot | None = data.get("bot") or event.bot
        if not user or not bot or _is_admin(user.id):
            return await handler(event, data)

        # Первое действие пропускаем свободно (мягкий гейт)
        prev_actions = await _get_and_bump_free_action(user.id)
        if prev_actions == 0:
            return await handler(event, data)

        if await is_user_subscribed(bot, user.id):
            return await handler(event, data)

        text = (
            "✨ <b>Доступ к следующему раскладу</b>\n\n"
            f"Чтобы продолжить расклады с 20 ИИ-наставниками, подпишись на наш канал {CHANNEL_USERNAME} — "
            "там ежедневные знаки, мини-сериалы и секретные коды энергии.\n\n"
            "После подписки нажми <b>«✅ Проверить подписку»</b> 👇"
        )
        try:
            await event.answer()
        except Exception:
            pass
        if event.message:
            await ghost_edit(
                bot,
                event.message.chat.id,
                text,
                message_id=event.message.message_id,
                reply_markup=_sub_gate_kb(),
            )
        return None


@router.callback_query(F.data == "tg:check_sub")
async def cb_check_subscription(callback: CallbackQuery):
    if not callback.from_user or not callback.bot:
        return
    subscribed = await is_user_subscribed(callback.bot, callback.from_user.id, bypass_cache=True)
    if subscribed:
        await callback.answer("Подписка подтверждена! Добро пожаловать ✨")
        text = (
            "✅ <b>Подписка на канал подтверждена!</b>\n\n"
            "Добро пожаловать в круг АНТИ-ТАР. Теперь тебе открыты все расклады и 20 ИИ-наставников."
        )
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔮 Перейти к раскладам", callback_data="tg:tarot_menu")],
                [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
            ]
        )
        if callback.message:
            await ghost_edit(
                callback.bot,
                callback.message.chat.id,
                text,
                message_id=callback.message.message_id,
                reply_markup=kb,
            )
    else:
        await callback.answer(
            f"Пока не вижу подписку на {CHANNEL_USERNAME}. Подпишись и нажми ещё раз!",
            show_alert=True,
        )


async def _strict_is_channel_member(bot: Bot, tg_id: int) -> bool:
    """Строгая проверка подписки для начисления бонуса (fail-closed: при ошибке API бонус не выдаётся)."""
    if not CHANNEL_USERNAME:
        return False
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=tg_id)
        status = str(getattr(member, "status", "") or "").lower()
        if "." in status:
            status = status.split(".")[-1]
        return status in ("member", "administrator", "creator")
    except Exception as exc:
        logger.debug(f"[ChannelBonus] get_chat_member({CHANNEL_USERNAME}, {tg_id}) failed: {exc}")
        return False


async def send_daily_channel_sub_bonuses(bot: Bot) -> None:
    """Ежедневно автоматически начисляет +50 энергии всем подписчикам @antitar_channel и шлёт уведомление."""
    if not SUB_GATE_ENABLED or CHANNEL_DAILY_BONUS <= 0 or not CHANNEL_USERNAME:
        return

    today_str = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    lock_key = f"tg_cron:channel_sub_bonus:{today_str}"
    try:
        acquired = await redis_client.set(lock_key, "1", ex=23 * 3600, nx=True)
        if not acquired:
            logger.info(f"[ChannelBonus] already ran today ({today_str})")
            return
    except Exception as e:
        logger.warning(f"[ChannelBonus] redis lock error: {e}")

    try:
        users = await get_all_users()
    except Exception as e:
        logger.error(f"[ChannelBonus] failed to fetch users: {e}")
        return

    targets = [
        u for u in (users or [])
        if u.get("tg_id") and u.get("account_id") and u.get("is_registered") and u.get("is_subscribed", True) is not False
    ]
    if not targets:
        return

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🔮 Сделать расклад", callback_data="tg:tarot_menu")],
        ]
    )
    msg_text = (
        f"🎁 <b>Вам начислен бонус +{CHANNEL_DAILY_BONUS} ✨ за подписку на канал {CHANNEL_USERNAME}!</b>\n\n"
        "Энергия уже на вашем балансе — заходите вытянуть карту дня или задать вопрос любому из 20 ИИ-наставников."
    )

    awarded = 0
    for user in targets:
        tg_id = int(user["tg_id"])
        account_id = user["account_id"]

        if not await _strict_is_channel_member(bot, tg_id):
            await asyncio.sleep(0.03)
            continue

        try:
            await add_energy_by_account(account_id, CHANNEL_DAILY_BONUS)
        except Exception as exc:
            logger.warning(f"[ChannelBonus] add_energy failed for tg_id={tg_id}: {exc}")
            continue

        try:
            await bot.send_message(
                chat_id=tg_id,
                text=msg_text,
                parse_mode=ParseMode.HTML,
                reply_markup=kb,
            )
            awarded += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(float(e.retry_after) + 0.5, 10.0))
            try:
                await bot.send_message(
                    chat_id=tg_id,
                    text=msg_text,
                    parse_mode=ParseMode.HTML,
                    reply_markup=kb,
                )
                awarded += 1
            except Exception:
                pass
        except TelegramForbiddenError:
            try:
                await update_tg_user(tg_id, {"is_subscribed": False})
            except Exception:
                pass
        except Exception as exc:
            logger.debug(f"[ChannelBonus] send_message failed for tg_id={tg_id}: {exc}")

        await asyncio.sleep(0.06)

    logger.info(f"[ChannelBonus] awarded +{CHANNEL_DAILY_BONUS} energy to {awarded}/{len(targets)} TG users")

