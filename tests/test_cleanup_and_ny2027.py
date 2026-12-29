"""Тесты авточистки неактивных (>7 дн.), экономии AI-токенов и новогоднего подарка +2027 ✨."""

import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from database.users import (
    cleanup_inactive_users,
    find_inactive_users_for_cleanup,
    get_user_last_activity,
    is_user_inactive,
    is_user_protected_from_cleanup,
)


def _utc(y, m, d, hh=12, mm=0):
    return datetime.datetime(y, m, d, hh, mm, tzinfo=datetime.timezone.utc)


def test_last_activity_falls_back_to_created_at_and_picks_latest():
    u_none = {"created_at": "2026-12-10T10:00:00+00:00"}
    assert get_user_last_activity(u_none) == _utc(2026, 12, 10, 10, 0)

    u_both = {
        "created_at": "2026-12-01T10:00:00+00:00",
        "last_active_date": "2026-12-20T10:00:00+00:00",
        "purchased_sections": {"stats_last_action_at": "2026-12-28T15:30:00Z"},
    }
    assert get_user_last_activity(u_both) == _utc(2026, 12, 28, 15, 30)


def test_find_inactive_users_protects_admins_vips_and_active(monkeypatch):
    monkeypatch.setenv("ADMIN_ID", "27260796")
    monkeypatch.setenv("TG_ADMIN_ID", "5178416366")
    now = _utc(2026, 12, 29, 12, 0)

    users = [
        # Админ неактивен 20 дней -> защищён
        {"vk_id": 27260796, "tg_id": 5178416366, "last_active_date": "2026-12-09T10:00:00Z"},
        # Активный VIP неактивен 20 дней -> защищён
        {
            "vk_id": 138824838,
            "last_active_date": "2026-12-09T10:00:00Z",
            "vip_unlimited_expires_at": "2027-01-06T00:00:00Z",
        },
        # Активный юзер (3 дня назад) -> остаётся
        {"tg_id": 344183192, "last_active_date": "2026-12-26T12:00:00Z"},
        # Незарегистрированный юзер без last_active_date, создан 15 дней назад -> к удалению
        {"vk_id": 1136190208, "is_registered": False, "created_at": "2026-12-14T10:00:00Z"},
        # Неактивный TG-юзер 18 дней -> к удалению
        {"tg_id": 8211569747, "is_registered": True, "last_active_date": "2026-12-11T10:00:00Z"},
    ]

    to_delete, protected = find_inactive_users_for_cleanup(users, days=7, now=now)
    deleted_ids = {u.get("vk_id") or u.get("tg_id") for u in to_delete}
    protected_ids = {u.get("vk_id") or u.get("tg_id") for u in protected}

    assert deleted_ids == {1136190208, 8211569747}
    assert protected_ids == {27260796, 138824838}
    assert is_user_inactive(users[2], days=7, now=now) is False
    assert is_user_protected_from_cleanup(users[0], now=now) is True
    assert is_user_protected_from_cleanup(users[1], now=now) is True


@pytest.mark.asyncio
async def test_cleanup_inactive_users_executes_deletes(monkeypatch):
    monkeypatch.setenv("ADMIN_ID", "27260796")
    now = _utc(2027, 1, 2, 12, 0)
    fake_users = [
        {"account_id": "acc-1", "vk_id": 111, "created_at": "2026-12-10T00:00:00Z"},
        {"account_id": "acc-2", "tg_id": 222, "last_active_date": "2027-01-01T12:00:00Z"},
    ]
    with (
        patch("database.core.get_all_users", new=AsyncMock(return_value=fake_users)),
        patch("database.users.delete_user_record", new=AsyncMock(return_value=True)) as mock_del,
    ):
        report = await cleanup_inactive_users(days=7, dry_run=False, now=now)

    assert report["total"] == 2
    assert report["candidates"] == 1
    assert report["deleted"] == 1
    assert report["failed"] == 0
    mock_del.assert_awaited_once_with(fake_users[0])


@pytest.mark.asyncio
async def test_daily_whispers_skips_inactive_and_saves_ai_tokens():
    from bots.tg.scheduler import send_daily_whispers

    old_date = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=15)).isoformat()
    fake_users = [
        {"tg_id": 1001, "is_registered": True, "is_subscribed": True, "last_active_date": old_date},
        {"tg_id": 1002, "is_registered": False, "is_subscribed": True, "created_at": old_date},
    ]
    fake_bot = MagicMock()
    fake_bot.send_message = AsyncMock()

    with (
        patch("bots.tg.scheduler.redis_client") as mock_redis,
        patch("bots.tg.scheduler.get_all_users", new=AsyncMock(return_value=fake_users)),
        patch("bots.tg.scheduler._generate_daily_whisper", new=AsyncMock(return_value="hi")) as mock_gen,
    ):
        mock_redis.set = AsyncMock(return_value=True)
        await send_daily_whispers(fake_bot)

    mock_gen.assert_not_awaited()
    fake_bot.send_message.assert_not_awaited()


@pytest.mark.asyncio
async def test_run_inactive_cleanup_respects_start_date_gate(monkeypatch):
    from bots.tg.scheduler import run_inactive_users_cleanup

    monkeypatch.setenv("INACTIVE_CLEANUP_START_DATE", "2099-01-01")
    with (
        patch("bots.tg.scheduler.get_system_config", new=AsyncMock(return_value="1")),
        patch("bots.tg.scheduler.cleanup_inactive_users", new=AsyncMock()) as mock_clean,
    ):
        res = await run_inactive_users_cleanup(bot=None, force=False)

    assert res.get("skipped") is True
    assert res.get("reason") == "before_start_date"
    mock_clean.assert_not_awaited()


@pytest.mark.asyncio
async def test_ny2027_gift_claim_is_idempotent():
    from bots.tg.handlers.perks import NY2027_GIFT_AMOUNT, cb_ny2027_gift

    user_before = {
        "account_id": "acc-ny-1",
        "tg_id": 555,
        "balance": 100,
        "purchased_sections": {},
    }
    user_after = {
        "account_id": "acc-ny-1",
        "tg_id": 555,
        "balance": 100 + NY2027_GIFT_AMOUNT,
        "purchased_sections": {"ny2027_gift_claimed": True},
    }

    cb = MagicMock()
    cb.from_user = SimpleNamespace(id=555)
    cb.message = SimpleNamespace(chat=SimpleNamespace(id=555), message_id=42)
    cb.bot = MagicMock()
    cb.answer = AsyncMock()

    with (
        patch("bots.tg.handlers.perks.get_user_by_tg", new=AsyncMock(side_effect=[user_before, user_before, user_after])),
        patch("bots.tg.handlers.perks.acquire_distributed_lock", new=AsyncMock(return_value=True)),
        patch("bots.tg.handlers.perks.release_distributed_lock", new=AsyncMock()),
        patch("bots.tg.handlers.perks.add_energy_by_account", new=AsyncMock(return_value=True)) as mock_add,
        patch("bots.tg.handlers.perks.update_tg_user", new=AsyncMock(return_value=user_after)) as mock_upd,
        patch("bots.tg.handlers.perks.ghost_edit", new=AsyncMock()) as mock_edit,
    ):
        await cb_ny2027_gift(cb)

    mock_add.assert_awaited_once_with("acc-ny-1", 2027)
    mock_upd.assert_awaited_once()
    mock_edit.assert_awaited_once()

    # Повторное нажатие — не начисляет повторно
    cb2 = MagicMock()
    cb2.from_user = SimpleNamespace(id=555)
    cb2.message = SimpleNamespace(chat=SimpleNamespace(id=555), message_id=42)
    cb2.bot = MagicMock()
    cb2.answer = AsyncMock()

    with (
        patch("bots.tg.handlers.perks.get_user_by_tg", new=AsyncMock(return_value=user_after)),
        patch("bots.tg.handlers.perks.acquire_distributed_lock", new=AsyncMock(return_value=True)),
        patch("bots.tg.handlers.perks.release_distributed_lock", new=AsyncMock()),
        patch("bots.tg.handlers.perks.add_energy_by_account", new=AsyncMock()) as mock_add2,
    ):
        await cb_ny2027_gift(cb2)

    mock_add2.assert_not_awaited()
    cb2.answer.assert_awaited_once()
    assert "уже забрал" in cb2.answer.call_args.args[0]


def test_junk_account_protects_paying_active_and_friends():
    from database.users import is_junk_account

    # Пустой неиспользованный профиль -> мусор
    assert is_junk_account({"vk_id": 1, "balance": 50, "total_cards_received": 0}) is True
    assert is_junk_account({"tg_id": 2, "balance": 400, "welcome_bonus_received": True}) is True

    # Пользовался картами -> НЕ мусор (спящий, не удаляем)
    assert is_junk_account({"vk_id": 3, "balance": 50, "total_cards_received": 1}) is False
    # Платил рублями -> НЕ мусор
    assert is_junk_account({"vk_id": 4, "balance": 0, "purchased_sections": {"stats_total_rubles": 299}}) is False
    # Купил Полную Натальную Карту -> НЕ мусор
    assert is_junk_account({"vk_id": 5, "balance": 0, "has_full_chart": True}) is False
    # Друг/тестер с большим балансом или заметкой админа -> НЕ мусор
    assert is_junk_account({"vk_id": 6, "balance": 40_000_000}) is False
    assert is_junk_account({"tg_id": 7, "balance": 50, "admin_note": "Мой бро"}) is False


def test_campaigns_audience_dedup_and_window():
    from modules.campaigns import NY2027_WINDOW, in_window, tg_audience, vk_audience

    users = [
        {"vk_id": 10, "tg_id": 100, "purchased_sections": {}},  # связанный живой -> только в TG
        {"vk_id": 20, "tg_id": 200, "purchased_sections": {"tg_blocked": True}},  # TG блок -> только в VK
        {"vk_id": 30},  # только VK
        {"tg_id": 300},  # только TG
    ]
    assert [u["tg_id"] for u in tg_audience(users)] == [100, 300]
    assert [u["vk_id"] for u in vk_audience(users)] == [20, 30]
    assert in_window(NY2027_WINDOW, _utc(2026, 12, 30, 10, 0)) is True
    assert in_window(NY2027_WINDOW, _utc(2026, 12, 29, 23, 0)) is False


def test_oculomancy_synthesize_handles_alias_and_skips_empty():
    from modules.payments.logic import synthesize_chat_text

    # Синоним intuition_unlock подхватывается, а пустой daily_mudras не рисует пустой заголовок
    text = synthesize_chat_text(
        {
            "iris_or_line_decoding": "Глубокий взгляд",
            "spiritual_vulnerability": "Усталость",
            "intuition_unlock": "Сильная интуиция",
            "daily_mudras": "",
        },
        "oculomancy",
    )
    assert "РАСКРЫТИЕ ДАРА:\nСильная интуиция" in text
    assert "ПРАКТИКА СОНАСТРОЙКИ" not in text

