"""Сезонные и сервисные кампании АНТИ-ТАР (общая логика VK + Telegram).

Здесь только платформенно-независимое: тексты, окна автозапуска, отбор аудитории
и Redis-ключи «уже отправлено». Отправка живёт в платформенных модулях:
TG - bots/tg/scheduler.py, VK - modules/campaigns_vk.py.

Почему окна, а не точное время: Render может спать/перезапускаться, и разовый
DateTrigger молча пропускается. Тик раз в 15 минут + Redis NX-ключ гарантирует
ровно одну отправку на платформу в пределах окна, даже после рестарта.
"""

import datetime
import os
from typing import Any, Dict, Iterable

from database.users import find_inactive_users_for_cleanup

UTC = datetime.timezone.utc

NY2027_GIFT_AMOUNT = 2027
NY2027_WINDOW = (
    datetime.datetime(2026, 12, 30, 9, 0, tzinfo=UTC),   # 30.12 12:00 МСК
    datetime.datetime(2027, 1, 1, 21, 0, tzinfo=UTC),    # 02.01 00:00 МСК
)

# Авточистка стартует после праздников: 1-8 января люди не открывают ботов,
# и чистка 1 января снесла бы живых людей просто за то, что они праздновали.
INACTIVE_CLEANUP_DEFAULT_START = "2027-01-10"
INACTIVE_CLEANUP_CONFIG_KEY = "system_config:inactive_cleanup_enabled"
CLEANUP_WARN_WINDOW = (
    datetime.datetime(2027, 1, 5, 9, 0, tzinfo=UTC),     # 05.01 12:00 МСК
    datetime.datetime(2027, 1, 7, 9, 0, tzinfo=UTC),
)

CAMPAIGN_NY2027 = "ny2027_gift"
CAMPAIGN_CLEANUP_WARN = "cleanup_warn_2027"
NY2027_PHOTO_REL = "uslugi/ny2027_greeting.jpeg"


def sent_key(campaign: str, platform: str) -> str:
    return f"broadcast:{campaign}:{platform}:sent"


def cleanup_start_date() -> datetime.date:
    raw = (os.getenv("INACTIVE_CLEANUP_START_DATE") or INACTIVE_CLEANUP_DEFAULT_START).strip()
    try:
        return datetime.date.fromisoformat(raw)
    except ValueError:
        return datetime.date.fromisoformat(INACTIVE_CLEANUP_DEFAULT_START)


def cleanup_start_label() -> str:
    return cleanup_start_date().strftime("%d.%m.%Y")


def in_window(window: tuple[datetime.datetime, datetime.datetime], now: datetime.datetime | None = None) -> bool:
    now_utc = now or datetime.datetime.now(UTC)
    return window[0] <= now_utc < window[1]


# ------------------------------------------------------------------ тексты ----

def ny2027_text(html: bool) -> str:
    b, _b = ("<b>", "</b>") if html else ("", "")
    return (
        f"🎄✨ {b}С наступающим Новым 2027 годом!{_b}\n\n"
        f"Команда {b}АНТИ-ТАР{_b} от всего сердца поздравляет тебя с праздником!\n\n"
        "Пусть в новом году рядом будут тёплые люди, в голове — ясность, в сердце — спокойствие и вера в себя, "
        "а каждый поворот судьбы ведёт к свету, любви и достатку.\n\n"
        f"Спасибо, что ты с нами. В подарок — {b}{NY2027_GIFT_AMOUNT} ✨ энергии{_b} на любые расклады, разборы и практики.\n\n"
        "Нажми кнопку ниже, чтобы забрать подарок 👇"
    )


def cleanup_warn_text(html: bool) -> str:
    b, _b = ("<b>", "</b>") if html else ("", "")
    return (
        f"🌙 {b}Твой профиль в АНТИ-ТАР ещё не активирован{_b}\n\n"
        "Ты заходил(а) к нам, но так и не открыл(а) ни одной карты. "
        f"С {b}{cleanup_start_label()}{_b} мы автоматически удаляем профили, которыми не пользовались больше 7 дней, "
        "чтобы бот работал быстрее для всех.\n\n"
        f"Чтобы сохранить профиль — просто вытяни свою {b}бесплатную Карту дня{_b}. "
        "Это займёт 10 секунд 👇"
    )


# --------------------------------------------------------------- аудитория ----

def _purchased(user: Dict[str, Any]) -> Dict[str, Any]:
    p = user.get("purchased_sections")
    return p if isinstance(p, dict) else {}


def is_tg_blocked(user: Dict[str, Any]) -> bool:
    """Пользователь заблокировал TG-бота (ставится при TelegramForbiddenError)."""
    return bool(_purchased(user).get("tg_blocked"))


def tg_audience(users: Iterable[Dict[str, Any]]) -> list[Dict[str, Any]]:
    """Все TG-пользователи, кроме заблокировавших бота (дедуп по tg_id)."""
    seen: set[int] = set()
    result: list[Dict[str, Any]] = []
    for u in users or []:
        tg_id = u.get("tg_id")
        if not tg_id or is_tg_blocked(u):
            continue
        tid = int(tg_id)
        if tid in seen:
            continue
        seen.add(tid)
        result.append(u)
    return result


def vk_audience(users: Iterable[Dict[str, Any]]) -> list[Dict[str, Any]]:
    """VK-пользователи без живой TG-привязки: связанные профили получают сообщение в TG,
    чтобы один человек не получил одно и то же дважды."""
    seen: set[int] = set()
    result: list[Dict[str, Any]] = []
    for u in users or []:
        vk_id = u.get("vk_id")
        if not vk_id:
            continue
        if u.get("tg_id") and not is_tg_blocked(u):
            continue
        vid = int(vk_id)
        if vid in seen:
            continue
        seen.add(vid)
        result.append(u)
    return result


def cleanup_candidates(users: Iterable[Dict[str, Any]], now: datetime.datetime | None = None) -> list[Dict[str, Any]]:
    """Кто будет удалён в ближайшую чистку: неиспользованные профили без активности > 7 дн.
    на дату старта чистки. Предупреждение уходит только им, а не всей базе."""
    start = cleanup_start_date()
    ref_now = now or datetime.datetime.now(UTC)
    check_at = max(ref_now, datetime.datetime(start.year, start.month, start.day, 3, 0, tzinfo=UTC))
    to_delete, _ = find_inactive_users_for_cleanup(list(users or []), days=7, now=check_at)
    return to_delete
