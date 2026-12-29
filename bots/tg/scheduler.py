"""Планировщик фоновых рассылок, авточистки неактивных и новогодних подарков Telegram-бота АНТИ-ТАР."""

import asyncio
import datetime
import html
import os
from typing import Optional

from aiogram import Bot
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from ai.logic import filter_forbidden_content, generate_text
from bots.tg.autoposter import register_autoposter_job
from bots.tg.channel_gate import send_daily_channel_sub_bonuses
from bots.tg.ig_responder import register_ig_responder_job
from bots.tg.ui import resolve_asset_path
from cache import get_system_config, redis_client
from database import cleanup_inactive_users, get_all_users, is_user_inactive, update_tg_user
from modules.campaigns import (
    CAMPAIGN_CLEANUP_WARN,
    CAMPAIGN_NY2027,
    CLEANUP_WARN_WINDOW,
    INACTIVE_CLEANUP_CONFIG_KEY,
    INACTIVE_CLEANUP_DEFAULT_START,
    NY2027_GIFT_AMOUNT,
    NY2027_PHOTO_REL,
    NY2027_WINDOW,
    cleanup_candidates,
    cleanup_start_date,
    cleanup_warn_text,
    in_window,
    ny2027_text,
    sent_key,
    tg_audience,
)

_scheduler: Optional[AsyncIOScheduler] = None

NY2027_BROADCAST_SENT_TG_KEY = sent_key(CAMPAIGN_NY2027, "tg")
INACTIVE_WARNING_TEXT_TG = cleanup_warn_text(html=True)
NY2027_GREETING_TEXT_TG = ny2027_text(html=True)


def inactive_warning_kb_tg() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🃏 Вытянуть Карту дня", callback_data="tg:card_of_day")],
            [InlineKeyboardButton(text="✨ Остаться в АНТИ-ТАР", callback_data="tg:menu")],
        ]
    )


def ny2027_gift_kb_tg() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=f"🎁 Забрать {NY2027_GIFT_AMOUNT} ✨ энергии", callback_data="tg:ny2027_gift")],
        ]
    )


async def send_tg_campaign(
    bot: Bot,
    text: str,
    reply_markup: Optional[InlineKeyboardMarkup] = None,
    *,
    users_override: Optional[list[dict]] = None,
    photo_path: Optional[str] = None,
) -> dict:
    """Рассылает HTML-сообщение (или фото с подписью) с inline-кнопками пользователям Telegram."""
    users = users_override if users_override is not None else await get_all_users()
    targets = tg_audience(users or [])
    use_photo = bool(photo_path and os.path.isfile(photo_path))

    async def _send_one(uid: int) -> None:
        if use_photo:
            await bot.send_photo(
                chat_id=uid,
                photo=FSInputFile(photo_path),
                caption=text,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )
        else:
            await bot.send_message(
                chat_id=uid,
                text=text,
                parse_mode=ParseMode.HTML,
                reply_markup=reply_markup,
            )

    sent = 0
    failed = 0
    for u in targets:
        uid = int(u["tg_id"])
        try:
            await _send_one(uid)
            sent += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(float(e.retry_after) + 0.5, 10.0))
            try:
                await _send_one(uid)
                sent += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            failed += 1
            try:
                purchased = dict(u.get("purchased_sections") or {})
                purchased["tg_blocked"] = True
                await update_tg_user(uid, {"is_subscribed": False, "purchased_sections": purchased})
            except Exception:
                pass
        except Exception as e:
            failed += 1
            logger.debug(f"TG campaign send failed for tg_id={uid}: {e}")
        await asyncio.sleep(0.05)

    return {"total": len(targets), "sent": sent, "failed": failed}


async def send_ny2027_gift_broadcast_tg(bot: Bot, *, force: bool = False) -> dict:
    """Отправляет новогоднее поздравление с открыткой + кнопку подарка 2027 ✨ (защищено от дублей)."""
    key = sent_key(CAMPAIGN_NY2027, "tg")
    if not force:
        try:
            acquired = await redis_client.set(key, "1", ex=86400 * 30, nx=True)
            if not acquired:
                logger.info("TG scheduler: NY 2027 gift broadcast already sent, skipping")
                return {"skipped": True, "total": 0, "sent": 0, "failed": 0}
        except Exception as e:
            logger.warning(f"TG scheduler: redis lock error for NY 2027 broadcast: {e}")
    else:
        try:
            await redis_client.set(key, "1", ex=86400 * 30)
        except Exception:
            pass

    photo_path = resolve_asset_path(NY2027_PHOTO_REL)
    res = await send_tg_campaign(
        bot,
        ny2027_text(html=True),
        reply_markup=ny2027_gift_kb_tg(),
        photo_path=photo_path,
    )
    logger.info(f"TG NY 2027 gift broadcast done: sent={res['sent']}/{res['total']}, failed={res['failed']}")
    return res


async def send_cleanup_warning_broadcast_tg(bot: Bot, *, force: bool = False) -> dict:
    """Адресное предупреждение о чистке: уходит ТОЛЬКО кандидатам на удаление."""
    key = sent_key(CAMPAIGN_CLEANUP_WARN, "tg")
    if not force:
        try:
            acquired = await redis_client.set(key, "1", ex=86400 * 30, nx=True)
            if not acquired:
                return {"skipped": True, "total": 0, "sent": 0, "failed": 0}
        except Exception as e:
            logger.warning(f"TG scheduler: redis lock error for cleanup warn: {e}")
    else:
        try:
            await redis_client.set(key, "1", ex=86400 * 30)
        except Exception:
            pass

    users = await get_all_users()
    candidates = cleanup_candidates(users or [])
    res = await send_tg_campaign(
        bot,
        cleanup_warn_text(html=True),
        reply_markup=inactive_warning_kb_tg(),
        users_override=candidates,
    )
    logger.info(f"TG cleanup warning done: sent={res['sent']}/{res['total']}, failed={res['failed']}")
    return res


async def check_scheduled_campaigns_tg(bot: Bot) -> None:
    """Тик раз в 15 минут: запускает сезонные рассылки в пределах их окон (устойчиво к рестарту Render)."""
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    if in_window(NY2027_WINDOW, now_utc):
        await send_ny2027_gift_broadcast_tg(bot, force=False)
    if in_window(CLEANUP_WARN_WINDOW, now_utc):
        await send_cleanup_warning_broadcast_tg(bot, force=False)


def _get_tg_admin_ids() -> list[int]:
    raw = os.getenv("TG_ADMIN_ID") or os.getenv("ADMIN_ID") or ""
    result: list[int] = []
    for item in raw.split(","):
        clean = item.strip()
        if clean.isdigit():
            result.append(int(clean))
    return result


async def run_inactive_users_cleanup(bot: Optional[Bot] = None, *, force: bool = False) -> dict:
    """Ежедневная авточистка аккаунтов, неактивных более 7 дней (включается после даты старта)."""
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    today_str = now_utc.date().isoformat()

    if not force:
        enabled = (await get_system_config(INACTIVE_CLEANUP_CONFIG_KEY, default="1")) == "1"
        if not enabled:
            logger.info("TG scheduler: inactive users cleanup disabled via system_config")
            return {"skipped": True, "reason": "disabled"}

        start_date_str = (os.getenv("INACTIVE_CLEANUP_START_DATE") or INACTIVE_CLEANUP_DEFAULT_START).strip()
        try:
            start_date = datetime.date.fromisoformat(start_date_str)
            if now_utc.date() < start_date:
                logger.info(
                    f"TG scheduler: inactive cleanup scheduled to start on {start_date_str} "
                    f"(today is {today_str}), skipping"
                )
                return {"skipped": True, "reason": "before_start_date", "start_date": start_date_str}
        except ValueError:
            logger.warning(f"Invalid INACTIVE_CLEANUP_START_DATE={start_date_str!r}, proceeding")

        lock_key = f"cron:inactive_cleanup:{today_str}"
        try:
            acquired = await redis_client.set(lock_key, "1", ex=86400, nx=True)
            if not acquired:
                logger.info(f"TG scheduler: inactive cleanup already ran today ({today_str})")
                return {"skipped": True, "reason": "already_ran"}
        except Exception as e:
            logger.warning(f"TG scheduler: redis lock error for inactive cleanup: {e}")

    report = await cleanup_inactive_users(days=7, dry_run=False, now=now_utc)
    logger.info(
        f"🧹 Inactive users cleanup complete: deleted={report['deleted']}, "
        f"failed={report['failed']}, protected={report['protected']}, total_before={report['total']}"
    )

    if bot is not None and report.get("deleted", 0) > 0:
        summary = (
            "🧹 <b>Авточистка неактивных (>7 дн.) выполнена</b>\n\n"
            f"🗑 Удалено из базы: <b>{report['deleted']}</b>\n"
            f"🛡 Защищено (админы/VIP): <b>{report['protected']}</b>\n"
            f"⚠️ Ошибок: <b>{report['failed']}</b>"
        )
        for admin_id in _get_tg_admin_ids():
            try:
                await bot.send_message(chat_id=admin_id, text=summary, parse_mode=ParseMode.HTML)
            except Exception:
                pass
    return report


async def _generate_daily_whisper(skin: str = "olesya") -> Optional[str]:
    """Генерирует короткое утреннее напутствие дня через AI-движок."""
    prompt = (
        "Сформулируй короткий утренний шёпот дня и сакральное напутствие для путника (3-4 предложения, до 350 символов). "
        "Тёплый, вдохновляющий тон без воды и без markdown-звёздочек."
    )
    text = await generate_text(prompt=prompt, skin=skin, is_background=True)
    if not text or text == "ERROR_RPM_LIMIT":
        return None
    return filter_forbidden_content(text).strip()


async def send_daily_whispers(bot: Bot) -> None:
    """Рассылает утренний шёпот дня только активным (<=7 дн.) подписанным Telegram-пользователям."""
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    today_str = now_utc.date().isoformat()
    lock_key = f"tg_cron:daily_whisper:{today_str}"
    try:
        acquired = await redis_client.set(lock_key, "1", ex=3600, nx=True)
        if not acquired:
            logger.info(f"TG scheduler: daily whisper already ran today ({today_str})")
            return
    except Exception as e:
        logger.warning(f"TG scheduler: redis lock error: {e}")

    try:
        users = await get_all_users()
    except Exception as e:
        logger.error(f"TG scheduler: failed to fetch users: {e}")
        return

    targets = [
        u for u in (users or [])
        if u.get("tg_id")
        and u.get("is_registered")
        and u.get("is_subscribed", True) is not False
        and not (isinstance(u.get("purchased_sections"), dict) and u["purchased_sections"].get("whisper_muted"))
        and not is_user_inactive(u, days=7, now=now_utc)
    ]
    if not targets:
        logger.info("TG scheduler: no active eligible TG users for daily whisper (AI tokens saved)")
        return

    whisper_cache: dict[str, Optional[str]] = {}
    sent_count = 0

    for user in targets:
        tg_id = user.get("tg_id")
        skin = user.get("active_skin") or "olesya"

        if skin not in whisper_cache:
            whisper_cache[skin] = await _generate_daily_whisper(skin=skin)

        whisper = whisper_cache.get(skin)
        if not whisper:
            whisper = (
                "Пусть сегодняшний день принесёт ясность мыслей и тихую уверенность в каждом шаге. "
                "Прислушайся к знакам вокруг — пространство уже готовит для тебя верный поворот."
            )

        msg_text = f"🌅 <b>Утренний шёпот АНТИ-ТАР</b>\n\n{html.escape(whisper)}"
        try:
            await bot.send_message(
                chat_id=int(tg_id),
                text=msg_text,
                parse_mode=ParseMode.HTML,
            )
            sent_count += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(min(float(e.retry_after) + 0.5, 10.0))
            try:
                await bot.send_message(chat_id=int(tg_id), text=msg_text, parse_mode=ParseMode.HTML)
                sent_count += 1
            except Exception as retry_err:
                logger.debug(f"TG scheduler: retry failed for tg_id={tg_id}: {retry_err}")
        except TelegramForbiddenError:
            try:
                await update_tg_user(int(tg_id), {"is_subscribed": False})
            except Exception:
                pass
        except Exception as e:
            logger.debug(f"TG scheduler: failed to send whisper to tg_id={tg_id}: {e}")

        await asyncio.sleep(0.05)

    logger.info(f"TG scheduler: daily whispers sent to {sent_count}/{len(targets)} users")


def start_tg_scheduler(bot: Bot) -> AsyncIOScheduler:
    """Запускает AsyncIOScheduler с ежедневным кроном на 09:00 MSK (06:00 UTC) и автопостером."""
    global _scheduler
    if _scheduler is not None and _scheduler.running:
        return _scheduler

    _scheduler = AsyncIOScheduler(timezone=datetime.timezone.utc)
    _scheduler.add_job(
        send_daily_whispers,
        trigger=CronTrigger(hour=6, minute=0, timezone=datetime.timezone.utc),
        args=[bot],
        id="tg_daily_whisper",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.add_job(
        send_daily_channel_sub_bonuses,
        trigger=CronTrigger(hour=8, minute=0, timezone=datetime.timezone.utc),
        args=[bot],
        id="tg_daily_channel_sub_bonus",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.add_job(
        run_inactive_users_cleanup,
        trigger=CronTrigger(hour=3, minute=0, timezone=datetime.timezone.utc),
        args=[bot],
        id="tg_daily_inactive_cleanup",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.add_job(
        check_scheduled_campaigns_tg,
        trigger=IntervalTrigger(minutes=15),
        args=[bot],
        id="tg_scheduled_campaigns",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    register_autoposter_job(_scheduler, bot)
    register_ig_responder_job(_scheduler)
    _scheduler.start()
    logger.info("TG scheduler started (daily whisper, inactive cleanup, NY2027 gift, autoposter)")
    return _scheduler


def stop_tg_scheduler() -> None:
    """Останавливает планировщик Telegram-бота при завершении работы."""
    global _scheduler
    if _scheduler is not None:
        try:
            if _scheduler.running:
                _scheduler.shutdown(wait=False)
                logger.info("TG scheduler stopped")
        except Exception as e:
            logger.warning(f"TG scheduler shutdown error: {e}")
        finally:
            _scheduler = None
