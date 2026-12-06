"""Утилиты профиля, рангов, стрика, статус-фраз, лунного цикла и врат года для TG-бота."""

import datetime
import importlib.util
import os
import random
from typing import Any, Optional

from bots.tg.pdf_helper import get_consts_module
from database import update_tg_user

_seasonal_mod: Any = None

RANK_NAMES = [
    "Неофит",
    "Послушник",
    "Искатель",
    "Адепт",
    "Проводник",
    "Мастер Теней",
    "Верховный Жрец",
    "Хранитель Ключей",
    "Магистр Матрицы",
]


def _get_seasonal_module() -> Any:
    global _seasonal_mod
    if _seasonal_mod is None:
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        full_path = os.path.join(root, "modules", "utils", "seasonal.py")
        spec = importlib.util.spec_from_file_location("_tg_seasonal", full_path)
        if spec and spec.loader:
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            _seasonal_mod = mod
    return _seasonal_mod


def calculate_rank(user: dict) -> tuple[int, str]:
    """Точная копия расчёта уровня и ранга из VK-бота."""
    unlocked = user.get("unlocked_cards") or {}
    unlocked_count = len(unlocked) if isinstance(unlocked, (dict, list)) else 0
    total_cards = int(user.get("total_cards_received") or 0)
    level = 1 + (unlocked_count // 5) + (total_cards // 10)
    rank = RANK_NAMES[min(max(0, level - 1) // 3, len(RANK_NAMES) - 1)]
    return level, rank


def grimoire_progress_bar(unlocked_count: int) -> str:
    filled = min(10, int((unlocked_count / 78) * 10))
    return "█" * filled + "░" * (10 - filled)


def get_skin_status_phrase(skin_key: str) -> str:
    try:
        consts = get_consts_module()
        phrase = consts.SKIN_STATUS_PHRASES.get(skin_key)
        if phrase:
            return phrase
        return random.choice(consts.MYSTIC_STATUS_PHRASES)
    except Exception:
        return "Звёзды слышат твой запрос."


def get_lunar_phase_info(now: Optional[datetime.datetime] = None) -> tuple[str, str]:
    """Возвращает (эмодзи + название фазы Луны, краткий смысл)."""
    if now is None:
        now = datetime.datetime.now(datetime.timezone.utc)
    # Опорное новолуние: 2000-01-06 18:14 UTC, синодический месяц ~29.53059 дня
    ref = datetime.datetime(2000, 1, 6, 18, 14, tzinfo=datetime.timezone.utc)
    days = (now - ref).total_seconds() / 86400.0
    age = days % 29.53058867

    if age < 1.85 or age >= 27.68:
        return "🌑 Новолуние", "время тишины и загадывания намерений"
    if age < 7.38:
        return "🌒 Растущая Луна", "энергия набора силы и новых шагов"
    if age < 11.07:
        return "🌓 Первая четверть", "момент решительных действий"
    if age < 14.77:
        return "🌔 Прибывающая Луна", "усиление интуиции и притяжения"
    if age < 16.61:
        return "🌕 Полнолуние", "пик магии, ясности и откровений"
    if age < 22.15:
        return "🌖 Убывающая Луна", "время анализа и завершения лишнего"
    return "🌗 Старая Луна", "глубокое очищение и отдых души"


def get_seasonal_line() -> str:
    try:
        mod = _get_seasonal_module()
        gate = mod.get_seasonal_context() if mod else None
        if gate:
            return f"✨ Врата года: <b>{gate['name']}</b> ({gate['energy']})"
    except Exception:
        pass
    return ""


async def touch_daily_streak(tg_id: int, user: dict) -> dict:
    """Обновляет visit_streak и last_active_date при первом визите за день."""
    today = datetime.datetime.now(datetime.timezone.utc).date()
    today_str = today.isoformat()
    last_str = (user.get("last_active_date") or "").strip()
    if last_str == today_str:
        return user

    current_streak = int(user.get("visit_streak") or 0)
    yesterday_str = (today - datetime.timedelta(days=1)).isoformat()
    new_streak = (current_streak + 1) if last_str == yesterday_str else max(1, 1)

    updated = await update_tg_user(
        tg_id,
        {"last_active_date": today_str, "visit_streak": new_streak},
    )
    return updated or {**user, "last_active_date": today_str, "visit_streak": new_streak}
