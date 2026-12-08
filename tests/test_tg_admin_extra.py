"""Расширенная админка: сегменты, парсинг сумм, клавиатуры."""

from unittest.mock import AsyncMock, patch

from bots.tg.handlers import admin_extra


def test_segments_split_users():
    users = [
        {"tg_id": 1, "is_registered": True, "balance": 500, "purchased_sections": {"sex": True}},
        {"tg_id": 2, "is_registered": False, "balance": 10, "purchased_sections": {}},
        {"tg_id": 3, "is_registered": True, "balance": 20, "purchased_sections": {}},
    ]
    counts = {k: sum(1 for u in users if pred(u)) for k, (_, pred) in admin_extra._SEGMENTS.items()}
    assert counts == {"all": 3, "unreg": 1, "reg": 2, "nopay": 2, "lowbal": 2}


def test_has_purchase_ignores_unknown_flags():
    assert not admin_extra._has_purchase({"purchased_sections": {"admin_note": "x", "sex": False}})
    assert not admin_extra._has_purchase({"purchased_sections": None})
    assert admin_extra._has_purchase({"has_full_chart": True})
    assert admin_extra._has_purchase({"purchased_sections": {"all": True}})


def test_rub_amount_parses_labels():
    assert admin_extra._rub_amount({"amount": "299 ₽"}) == 299
    assert admin_extra._rub_amount({"amount": "$ 5"}) == 0
    assert admin_extra._rub_amount({}) == 0


def test_pct_handles_zero():
    assert admin_extra._pct(3, 0) == "0%"
    assert admin_extra._pct(1, 4) == "25%"


def test_hms():
    assert admin_extra._hms(0) == "0ч 00м"
    assert admin_extra._hms(3725) == "1ч 02м"
    assert admin_extra._hms(-5) == "0ч 00м"


async def test_energy_op_rejects_unknown_user():
    with patch.object(admin_extra, "_resolve_user_by_token", AsyncMock(return_value=None)):
        ok, msg = await admin_extra._energy_op("123", "give", 10)
    assert ok is False and "не найден" in msg


async def test_energy_op_give_under_lock():
    user = {"account_id": "acc-1"}
    with (
        patch.object(admin_extra, "_resolve_user_by_token", AsyncMock(return_value=user)),
        patch.object(admin_extra, "acquire_distributed_lock", AsyncMock(return_value=True)) as lock,
        patch.object(admin_extra, "release_distributed_lock", AsyncMock()) as unlock,
        patch.object(admin_extra, "add_energy_by_account", AsyncMock(return_value=True)) as add,
    ):
        ok, _ = await admin_extra._energy_op("123", "give", 10)
    assert ok
    add.assert_awaited_once_with("acc-1", 10)
    lock.assert_awaited_once()
    unlock.assert_awaited_once()


async def test_energy_op_take_fails_on_insufficient_balance():
    user = {"account_id": "acc-1"}
    with (
        patch.object(admin_extra, "_resolve_user_by_token", AsyncMock(return_value=user)),
        patch.object(admin_extra, "acquire_distributed_lock", AsyncMock(return_value=True)),
        patch.object(admin_extra, "release_distributed_lock", AsyncMock()),
        patch.object(admin_extra, "spend_user_balance_by_account", AsyncMock(return_value=None)) as spend,
    ):
        ok, _ = await admin_extra._energy_op("123", "take", 10)
    assert not ok
    spend.assert_awaited_once_with("acc-1", 10)


async def test_energy_op_respects_lock():
    user = {"account_id": "acc-1"}
    with (
        patch.object(admin_extra, "_resolve_user_by_token", AsyncMock(return_value=user)),
        patch.object(admin_extra, "acquire_distributed_lock", AsyncMock(return_value=False)),
        patch.object(admin_extra, "add_energy_by_account", AsyncMock()) as add,
    ):
        ok, _ = await admin_extra._energy_op("123", "give", 10)
    assert not ok
    add.assert_not_awaited()
