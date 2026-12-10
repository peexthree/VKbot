"""Tests for TMA & TG skin categories, ownership sync, and quest-only unlock rules."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from bots.tg.handlers.skins_grimoire import _QUEST_SKINS, get_skin_category
from bots.tg.tma_api import _build_personas_payload, handle_tma_skin


def test_personas_payload_respects_categories_and_ownership():
    user = {
        "tg_id": 123456,
        "account_id": "acc-1",
        "active_skin": "rasputin",
        "purchased_skins": ["olesya", "rasputin"],
        "visit_streak": 7,
    }
    personas = {p["key"]: p for p in _build_personas_payload(user)}

    assert personas["olesya"]["category"] == "free"
    assert personas["olesya"]["cost"] == 0
    assert personas["olesya"]["is_owned"] is True

    assert personas["rasputin"]["category"] == "premium"
    assert personas["rasputin"]["can_buy"] is True
    assert personas["rasputin"]["cost"] == 1500  # единый прайс с VK (спринт 2026-12)
    assert personas["rasputin"]["is_owned"] is True
    assert personas["rasputin"]["is_active"] is True

    assert personas["kaliostro"]["category"] == "premium"
    assert personas["kaliostro"]["can_buy"] is True
    assert personas["kaliostro"]["cost"] == 1500
    assert personas["kaliostro"]["is_owned"] is False

    # Quest-only skins cannot be bought for 500
    assert personas["fluffy"]["category"] == "quest"
    assert personas["fluffy"]["can_buy"] is False
    assert personas["fluffy"]["cost"] == 0
    assert personas["fluffy"]["quest_completed"] is False
    assert personas["fluffy"]["quest_text"]

    # Vanga quest is completed with visit_streak >= 7
    assert personas["vanga"]["category"] == "quest"
    assert personas["vanga"]["can_buy"] is False
    assert personas["vanga"]["cost"] == 0
    assert personas["vanga"]["quest_completed"] is True


@pytest.mark.asyncio
async def test_tma_skin_blocks_buying_incomplete_quest_skin():
    user = {
        "tg_id": 123456,
        "account_id": "acc-1",
        "balance": 1000,
        "active_skin": "olesya",
        "purchased_skins": ["olesya"],
        "active_referrals_count": 0,
    }
    req = SimpleNamespace(
        headers={},
        app={},
        json=AsyncMock(return_value={"skin": "fluffy"}),
    )

    with (
        patch("bots.tg.tma_api._authenticate", return_value=({"id": 123456}, None)),
        patch("bots.tg.tma_api.get_user_by_tg", new=AsyncMock(return_value=user)),
        patch("bots.tg.tma_api.acquire_distributed_lock", new=AsyncMock(return_value=True)),
        patch("bots.tg.tma_api.release_distributed_lock", new=AsyncMock()),
        patch("bots.tg.tma_api.spend_user_balance_by_account", new=AsyncMock()) as mock_spend,
    ):
        resp = await handle_tma_skin(req)

    assert resp.status == 403
    body = json.loads(resp.text)
    assert body["ok"] is False
    mock_spend.assert_not_awaited()


@pytest.mark.asyncio
async def test_tma_skin_claims_completed_quest_skin_for_free():
    user = {
        "tg_id": 123456,
        "account_id": "acc-1",
        "balance": 1000,
        "active_skin": "olesya",
        "purchased_skins": ["olesya"],
        "visit_streak": 7,
    }
    updated_user = {
        **user,
        "active_skin": "vanga",
        "purchased_skins": ["olesya", "vanga"],
    }
    req = SimpleNamespace(
        headers={},
        app={},
        json=AsyncMock(return_value={"skin": "vanga"}),
    )

    with (
        patch("bots.tg.tma_api._authenticate", return_value=({"id": 123456}, None)),
        patch("bots.tg.tma_api.get_user_by_tg", new=AsyncMock(return_value=user)),
        patch("bots.tg.tma_api.acquire_distributed_lock", new=AsyncMock(return_value=True)),
        patch("bots.tg.tma_api.release_distributed_lock", new=AsyncMock()),
        patch("bots.tg.tma_api.spend_user_balance_by_account", new=AsyncMock()) as mock_spend,
        patch("bots.tg.tma_api.update_tg_user", new=AsyncMock(return_value=updated_user)),
    ):
        resp = await handle_tma_skin(req)

    assert resp.status == 200
    body = json.loads(resp.text)
    assert body["ok"] is True
    assert body["claimed"] is True
    assert body["active_skin"] == "vanga"
    assert "vanga" in body["purchased_skins"]
    assert body["balance"] == 1000
    mock_spend.assert_not_awaited()


def test_all_quest_skins_have_quest_category():
    for key in _QUEST_SKINS:
        assert get_skin_category(key) == "quest"
