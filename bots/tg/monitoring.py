"""Мониторинг Telegram-бота АНТИ-ТАР:
- алерты админу в личку (новый пользователь, ошибки) через фоновую очередь;
- журнал действий пользователей в таблице events (fire-and-forget);
- middleware для записи каждого сообщения и нажатия кнопки.
"""

import asyncio
import html
import os
import time
from collections import OrderedDict
from typing import Any, Optional

from aiogram import BaseMiddleware, Bot
from aiogram.types import CallbackQuery, Message, TelegramObject
from loguru import logger

from cache import acquire_distributed_lock, get_system_config
from database import add_event, get_user_by_tg, get_user_count

# ---------------------------------------------------------------- алерты ----

_alert_queue: asyncio.Queue = asyncio.Queue(maxsize=60)
_alert_worker_task: Optional[asyncio.Task] = None
_sink_id: Optional[int] = None
_bot: Optional[Bot] = None

# Дедуп алертов: fingerprint -> monotonic ts последней отправки.
_ALERT_DEDUP_TTL = 600  # одна и та же ошибка - не чаще 1 раза в 10 минут
_alert_seen: OrderedDict = OrderedDict()
_alert_seen_max = 200

# Сильные ссылки на фоновые таски (защита от GC, как в database/core.py)
_tasks: set = set()


def _now() -> float:
    return time.monotonic()


def get_admin_ids() -> list[int]:
    """Список TG-ID админов из TG_ADMIN_ID / ADMIN_ID (через запятую)."""
    raw = os.getenv("TG_ADMIN_ID") or os.getenv("ADMIN_ID") or ""
    return [int(x) for x in raw.split(",") if x.strip().lstrip("-").isdigit()]


def _dedup_check(fingerprint: str) -> bool:
    """True - алерт уже отправлялся недавно (дедуп), False - пропускаем и запоминаем."""
    now = _now()
    while _alert_seen and now - _alert_seen[next(iter(_alert_seen))] > _ALERT_DEDUP_TTL:
        _alert_seen.popitem(last=False)
    if fingerprint in _alert_seen and now - _alert_seen[fingerprint] < _ALERT_DEDUP_TTL:
        return True
    if len(_alert_seen) >= _alert_seen_max:
        _alert_seen.popitem(last=False)
    _alert_seen[fingerprint] = now
    return False


_started_at: float = time.time()
_alerts_sent: int = 0
_alerts_dropped: int = 0


def monitor_stats() -> dict:
    """Снимок состояния мониторинга для системного статуса в админке."""
    return {
        "uptime_sec": int(time.time() - _started_at),
        "queue_size": _alert_queue.qsize(),
        "sent": _alerts_sent,
        "dropped": _alerts_dropped,
        "worker_alive": _alert_worker_task is not None and not _alert_worker_task.done(),
        "admin_ids": get_admin_ids(),
    }


MUTE_ALL_KEY = "tg_alerts_muted_all"


def _mute_key(admin_id: int) -> str:
    return f"tg_alerts_muted:{admin_id}"


async def alerts_allowed(admin_id: int) -> bool:
    """Не выключены ли алерты глобально или для этого админа (False при сбое Redis)."""
    try:
        if await get_system_config(MUTE_ALL_KEY, "0") == "1":
            return False
        return await get_system_config(_mute_key(admin_id), "0") != "1"
    except Exception:  # noqa: BLE001
        return True


async def _alert_worker() -> None:
    """Шлёт алерты админам из очереди. Без loguru внутри - иначе sink зациклит отправку."""
    global _alerts_sent, _alerts_dropped
    while True:
        text = await _alert_queue.get()
        if text is None:  # стоп-сигнал
            return
        bot = _bot
        if bot is None:
            continue
        delivered = False
        for admin_id in get_admin_ids():
            try:
                if not await alerts_allowed(admin_id):
                    continue
                await bot.send_message(chat_id=admin_id, text=text, disable_web_page_preview=True)
                _alerts_sent += 1
                delivered = True
            except Exception as e:  # noqa: BLE001 - глушим: рекурсия sink'а опаснее
                print(f"[monitor] admin alert send failed: {type(e).__name__}: {e}")
            await asyncio.sleep(0.3)
        if not delivered:
            _alerts_dropped += 1


def queue_alert(text: str, fingerprint: Optional[str] = None) -> None:
    """Поставить алерт в очередь доставки админам (не блокирует вызывателя).

    Если fingerprint совпадает с недавним алертом - дедуп (не спамим повторами).
    """
    if not get_admin_ids():
        return
    if fingerprint is not None and _dedup_check(fingerprint):
        return
    try:
        _alert_queue.put_nowait(text)
    except asyncio.QueueFull:
        global _alerts_dropped
        _alerts_dropped += 1
        print("[monitor] alert queue full - dropping alert")


async def start_monitoring(bot: Bot) -> None:
    """Запустить фонового воркера алертов и loguru-sink для ошибок."""
    global _alert_worker_task, _sink_id, _bot, _started_at
    _bot = bot
    _started_at = time.time()
    if _sink_id is None:
        _sink_id = logger.add(_error_sink, level="ERROR")
    if _alert_worker_task is None or _alert_worker_task.done():
        _alert_worker_task = asyncio.create_task(_alert_worker())


def stop_monitoring() -> None:
    """Остановить мониторинг (sink + worker)."""
    global _sink_id, _alert_worker_task, _bot
    if _sink_id is not None:
        try:
            logger.remove(_sink_id)
        except (ValueError, TypeError):
            pass
        _sink_id = None
    if _alert_worker_task is not None:
        try:
            _alert_queue.put_nowait(None)  # стоп-сигнал
        except asyncio.QueueFull:
            _alert_worker_task.cancel()
        _alert_worker_task = None
    _bot = None


# -------------------------------------------------------------- ошибки ----

_MAX_ERR_LEN = 600


def _format_error_alert(where: str, detail: str) -> str:
    text = html.escape((detail or "неизвестная ошибка")[:_MAX_ERR_LEN])
    return (
        f"🚨 <b>Ошибка в ТГ-боте</b>\n\n"
        f"<b>Где:</b> {html.escape(where[:120])}\n"
        f"<pre>{text}</pre>"
    )


def _error_sink(message: Any) -> None:
    """Loguru-sink: перехватывает ERROR/CRITICAL и шлёт алерт админу (с дедупом)."""
    try:
        record = message.record
        if record["extra"].get("tg_no_alert"):
            return  # помечено «алерт уже отправлен вручную» - не дублируем
        where = f"{record['name']}.{record['function']}:{record['line']}"
        fingerprint = f"{where}|{record['message'][:120]}"
        queue_alert(_format_error_alert(where, detail=record["message"][:_MAX_ERR_LEN]), fingerprint)
    except Exception:  # noqa: BLE001 - sink не имеет права падать
        pass


def _update_brief(ev) -> str:
    """Краткое описание апдейта для алерта (без секретов)."""
    try:
        if isinstance(ev, Message) and ev.text:
            # Решение владельца (2026-12): сырой текст юзера в журнал/алерты не пишем -
            # только длину и саму команду, если это команда
            if ev.text.startswith("/"):
                return f"msg: {ev.text.split()[0][:32]} (len={len(ev.text)})"
            return f"msg: <текст, len={len(ev.text)}>"
        if isinstance(ev, Message):
            return "msg: <медиа>"
        if isinstance(ev, CallbackQuery) and ev.data:
            return f"cb: {ev.data[:100]}"
    except Exception:  # noqa: BLE001
        pass
    return "?"


async def _log_error_event(ev, detail: str) -> None:
    """Ошибка хендлера -> журнал events (tg_error), привязка к пользователю."""
    try:
        if ev is not None and getattr(ev, "from_user", None):
            await add_event(
                int(ev.from_user.id),
                "tg_error",
                {"err": detail[:400]},
                username=getattr(ev.from_user, "username", "") or "",
            )
    except Exception:  # noqa: BLE001
        pass


def register_error_handler(dp) -> None:
    """Глобальный обработчик исключений aiogram: лог + алерт админу + журнал."""

    async def _on_error(event) -> None:
        exc = event.exception
        ev = getattr(event.update, "event", None)
        where = "aiogram handler"
        detail = f"{type(exc).__name__}: {exc}"[:300]
        if isinstance(ev, (Message, CallbackQuery)) and getattr(ev, "from_user", None):
            where = f"handler @ user {ev.from_user.id}"
            detail = f"{detail}\nКонтекст: {_update_brief(ev)}"

        # Лог в Render с фулл-трейсбеком, но без повторного алерта (tg_no_alert).
        logger.opt(exception=exc).bind(tg_no_alert=True).error("TG handler crashed: {}", detail)

        # Алерт админу + запись в журнал (дедуп: одинаковые ошибки раз в 10 минут)
        queue_alert(
            _format_error_alert(where, detail),
            fingerprint=f"handler|{type(exc).__name__}|{str(exc)[:100]}",
        )
        await _log_error_event(ev, detail)

    dp.errors.register(_on_error)


# ------------------------------------------------------- новый юзер ----

_NEW_USER_LOCK_TTL = 7 * 24 * 3600


async def notify_new_user(
    bot: Bot,
    tg_id: int,
    first_name: str = "",
    tg_username: str = "",
    source: str = "direct",
) -> None:
    """Алерт админу о новом пользователе. Дедуп через distributed lock (7 дней)."""
    try:
        if not get_admin_ids():
            return
        if not await acquire_distributed_lock(f"tg:mon:new_user:{tg_id}", ttl=_NEW_USER_LOCK_TTL):
            return  # уведомляли недавно
        total = 0
        try:
            total = await get_user_count()
        except Exception:  # noqa: BLE001
            pass
        uname = f"@{html.escape(str(tg_username))}" if tg_username else "без username"
        name = html.escape(first_name or "Без имени")[:64]
        source_safe = html.escape(str(source))[:32]
        queue_alert(
            (
                f"🆕 <b>Новый пользователь в ТГ-боте!</b>\n\n"
                f"👤 <b>{name}</b> ({uname})\n"
                f"🆔 TG ID: <code>{tg_id}</code>\n"
                f"🔗 Источник: <b>{source_safe}</b>\n"
                f"👥 Всего в базе: <b>{total}</b>"
            ),
            fingerprint=None,
        )
        task = asyncio.create_task(
            add_event(tg_id, "tg_new_user", {"source": source[:64]}, username=tg_username or "")
        )
        _tasks.add(task)
        task.add_done_callback(_tasks.discard)
    except Exception as e:  # noqa: BLE001 - мониторинг не должен ломать /start
        logger.warning(f"notify_new_user failed for tg_id={tg_id}: {e}")


# ------------------------------------------------- журнал действий ----

class ActivityMonitorMiddleware(BaseMiddleware):
    """Пишет каждое сообщение и нажатие кнопки в журнал events (fire-and-forget).

    Подключается на root-роутер Telegram-бота: не влияет на обработку,
    ошибки логирования глушатся.
    """

    async def __call__(self, handler, event: TelegramObject, data: dict):
        if isinstance(handler, TelegramObject) and callable(event):
            handler, event = event, handler
        try:
            self._log_event(event)
        except Exception:  # noqa: BLE001 - мониторинг не должен ломать поток
            pass
        return await handler(event, data)

    def _log_event(self, event: TelegramObject) -> None:
        user = getattr(event, "from_user", None)
        if user is None or user.is_bot:
            return
        action = None
        meta: dict = {}
        if isinstance(event, Message):
            text = event.text or event.caption or ""
            if not text:
                media = "фото" if event.photo else ("голос" if event.voice else "медиа")
                text = f"[{media}]"
            action = "tg_message"
            # Решение владельца (2026-12): текст личных сообщений НЕ храним -
            # только тип, длину и саму команду для командных сообщений
            meta = {
                "text_len": len(text),
                "cmd": text.split()[0][:32] if text.startswith("/") else "",
            }
        elif isinstance(event, CallbackQuery):
            if not event.data:
                return
            action = "tg_callback"
            meta = {"cb": event.data[:100]}
        if action is None:
            return
        task = asyncio.create_task(
            add_event(user.id, action, meta, username=user.username or "")
        )
        _tasks.add(task)
        task.add_done_callback(_tasks.discard)


class BanGuardMiddleware(BaseMiddleware):
    """Не пропускает к хендлерам пользователей, замороженных админом
    (purchased_sections.admin_blocked). Профиль читается из локального кэша."""

    async def __call__(self, handler, event: TelegramObject, data: dict):
        if isinstance(handler, TelegramObject) and callable(event):
            handler, event = event, handler
        try:
            blocked = await self._is_blocked(event)
        except Exception:  # noqa: BLE001 - сбой проверки не должен блокировать юзеров
            blocked = False
        if blocked:
            try:
                await self._reject(event)
            except Exception:
                pass
            return None
        return await handler(event, data)

    @staticmethod
    async def _is_blocked(event: TelegramObject) -> bool:
        user = getattr(event, "from_user", None)
        if user is None or user.is_bot:
            return False
        profile = await get_user_by_tg(user.id)
        sections = (profile or {}).get("purchased_sections")
        return bool(isinstance(sections, dict) and sections.get("admin_blocked"))

    @staticmethod
    async def _reject(event: TelegramObject) -> None:
        if isinstance(event, Message):
            await event.answer("❄️ Аккаунт временно заморожен. Напиши в поддержку.")
        elif isinstance(event, CallbackQuery):
            await event.answer("❄️ Аккаунт временно заморожен.", show_alert=True)
