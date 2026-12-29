"""Тесты критических фиксов ядра Telegram-бота: startup, UI, кэш, скины, VIP, отмена расклада."""

import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

import database.core as db_core
import main_tg
from bots.tg import ui
from bots.tg.handlers import onboarding, perks, skins_grimoire, start, tarot_spreads


def test_invalidate_user_caches_evicts_cross_key_entries():
    db_core._user_cache.clear()
    u = {"account_id": "acc-99", "tg_id": 999, "vk_id": 111, "balance": 500}
    db_core._local_cache_put(("tg", 999), u)
    db_core._local_cache_put(111, u)
    db_core._local_cache_put(("acc", "acc-99"), u)

    db_core._invalidate_user_caches(account_id="acc-99")
    assert ("tg", 999) not in db_core._user_cache
    assert 111 not in db_core._user_cache
    assert ("acc", "acc-99") not in db_core._user_cache


def test_safe_truncate_html_closes_tags_and_respects_limit():
    long_html = "<b>Заголовок</b>\n" + ("<i>текст &amp; детали</i> " * 80)
    truncated = ui._safe_truncate_html(long_html, 1020)
    assert len(truncated) <= 1020
    assert truncated.count("<i>") == truncated.count("</i>")


@pytest.mark.asyncio
async def test_main_tg_startup_awaits_monitoring_and_preserves_updates(monkeypatch):
    monkeypatch.setenv("USE_WEBHOOKS", "true")
    monkeypatch.setenv("WEBHOOK_BASE_URL", "https://example.onrender.com")
    bot = SimpleNamespace(set_webhook=AsyncMock(), set_my_commands=AsyncMock())
    with (
        patch.object(main_tg, "init_db", AsyncMock()),
        patch.object(main_tg, "start_monitoring", AsyncMock()) as mon_mock,
        patch.object(main_tg, "start_tg_scheduler"),
    ):
        await main_tg._on_startup(bot)
    mon_mock.assert_awaited_once_with(bot)
    bot.set_webhook.assert_awaited_once()
    assert bot.set_webhook.call_args.kwargs["drop_pending_updates"] is False


@pytest.mark.asyncio
async def test_cb_link_info_does_not_raise_name_error():
    cb = SimpleNamespace(
        answer=AsyncMock(),
        message=SimpleNamespace(chat=SimpleNamespace(id=10), message_id=5),
        bot=AsyncMock(),
    )
    with patch.object(start, "ghost_edit", AsyncMock()) as ge_mock:
        await start.cb_link_info(cb)
    ge_mock.assert_awaited_once()


@pytest.mark.asyncio
async def test_cb_ob_skin_rejects_paid_skin():
    cb = SimpleNamespace(
        data="tg_ob:skin:rasputin",
        from_user=SimpleNamespace(id=55),
        message=SimpleNamespace(chat=SimpleNamespace(id=55), message_id=1),
        bot=AsyncMock(),
        answer=AsyncMock(),
    )
    with (
        patch.object(onboarding, "get_user_by_tg", AsyncMock(return_value={"balance": 50})),
        patch.object(onboarding, "update_tg_user", AsyncMock(return_value={"balance": 400})) as upd_mock,
        patch.object(onboarding, "set_fsm_state", AsyncMock()),
        patch.object(onboarding, "ghost_edit", AsyncMock()),
    ):
        await onboarding.cb_ob_skin(cb)
    upd_mock.assert_awaited_once()
    call_tg_id, call_updates = upd_mock.call_args.args
    assert call_tg_id == 55
    assert call_updates["active_skin"] == "olesya"
    assert call_updates["is_registered"] is True
    assert call_updates["welcome_bonus_received"] is True
    assert call_updates["balance"] == 400


@pytest.mark.asyncio
async def test_cb_skin_use_answers_callback_once():
    cb = SimpleNamespace(
        data="tg:skin_use:sheps_alex",
        from_user=SimpleNamespace(id=55),
        message=SimpleNamespace(chat=SimpleNamespace(id=55), message_id=1),
        bot=AsyncMock(),
        answer=AsyncMock(),
    )
    user = {"tg_id": 55, "active_skin": "olesya", "purchased_skins": ["olesya"]}
    with (
        patch.object(skins_grimoire, "get_user_by_tg", AsyncMock(return_value=user)),
        patch.object(skins_grimoire, "update_tg_user", AsyncMock(return_value=user)),
        patch.object(skins_grimoire, "ghost_edit", AsyncMock()),
    ):
        await skins_grimoire.cb_skin_use(cb)
    cb.answer.assert_awaited_once()


@pytest.mark.asyncio
async def test_cb_spread_cancel_clears_fsm_under_lock():
    cb = SimpleNamespace(
        data="tg:spread_cancel",
        from_user=SimpleNamespace(id=77),
        message=SimpleNamespace(chat=SimpleNamespace(id=77), message_id=2),
        bot=AsyncMock(),
        answer=AsyncMock(),
    )
    fsm_state = '{"step":"tg_spread_cut","cost":400,"drawn_cards":[],"account_id":"acc-77"}'
    with (
        patch.object(tarot_spreads, "acquire_distributed_lock", AsyncMock(return_value=True)) as lock_mock,
        patch.object(tarot_spreads, "release_distributed_lock", AsyncMock()) as unlock_mock,
        patch.object(tarot_spreads, "get_fsm_state", AsyncMock(return_value=fsm_state)),
        patch.object(tarot_spreads, "set_fsm_state", AsyncMock()) as clear_mock,
        patch.object(tarot_spreads, "add_energy_by_account", AsyncMock(return_value=True)) as refund_mock,
        patch.object(tarot_spreads, "_show_tarot_menu", AsyncMock()),
    ):
        await tarot_spreads.cb_spread_cancel(cb)
    lock_mock.assert_awaited_once()
    unlock_mock.assert_awaited_once()
    clear_mock.assert_awaited_once()
    refund_mock.assert_awaited_once_with("acc-77", 400)


@pytest.mark.asyncio
async def test_cb_buy_vip_extends_existing_expiry_and_grants_full_chart():
    future_exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=10)
    user = {
        "tg_id": 88,
        "account_id": "acc-88",
        "balance": 10000,
        "vip_unlimited_expires_at": future_exp.isoformat(),
        "purchased_sections": {},
        "purchased_skins": ["olesya"],
    }
    cb = SimpleNamespace(
        from_user=SimpleNamespace(id=88),
        message=SimpleNamespace(chat=SimpleNamespace(id=88), message_id=3),
        bot=AsyncMock(),
        answer=AsyncMock(),
    )
    captured = {}

    async def fake_update(tg_id, updates):
        captured.update(updates)
        return {**user, **updates}

    with (
        patch.object(perks, "get_user_by_tg", AsyncMock(return_value=user)),
        patch.object(perks, "acquire_distributed_lock", AsyncMock(return_value=True)),
        patch.object(perks, "release_distributed_lock", AsyncMock()),
        patch.object(perks, "spend_user_balance_by_account", AsyncMock(return_value=4100)),
        patch.object(perks, "update_tg_user", side_effect=fake_update),
        patch.object(perks, "ghost_edit", AsyncMock()),
    ):
        await perks.cb_buy_vip(cb)

    assert captured["has_full_chart"] is True
    assert captured["purchased_sections"]["all"] is True
    assert "saint_germain" in captured["purchased_skins"]
    new_exp = datetime.datetime.fromisoformat(captured["vip_unlimited_expires_at"])
    assert (new_exp - future_exp).days >= 29
