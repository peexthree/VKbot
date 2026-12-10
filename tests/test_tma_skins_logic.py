"""Tests for TMA & TG skin categories, ownership sync, and quest-only unlock rules."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from bots.tg.handlers.skins_grimoire import (
    _QUEST_SKINS,
    _get_skin_quest_progress,
    get_skin_category,
)
from bots.tg.tma_api import _build_personas_payload, _save_generated_tags_bg, handle_tma_skin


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


def test_quest_progress_vk_semantics_history_based():
    # VK-правда (решение владельца 2026-12): ai_mom/pythia/freud считаются
    # по readings_history, как авто-анлоки в VK, а не только по счётчикам
    user = {
        "rituals_count": 5,
        "dreams_analyzed_count": 3,
        "compatibility_partners_count": 1,
        "readings_history": (
            [{"section": "dream"}] * 10
            + [
                {"section": "synastry", "partner_name": "Анна"},
                {"section": "synastry", "partner_name": "Борис"},
                {"section": "synastry", "partner_name": "Вера"},
            ]
            + [{"section": "sex"}] * 20
        ),
    }
    assert _get_skin_quest_progress(user, "ai_mom")[0] is True  # 10+3+20 = 33 >= 30
    assert _get_skin_quest_progress(user, "pythia")[0] is True  # 10 dream в истории
    assert _get_skin_quest_progress(user, "freud")[0] is True  # 3 уникальных партнёра


def test_quest_progress_jack_sparrow_vk_share_only():
    # VK-правда: Джек открывается постом в VK, 15 карт больше не засчитываются
    rich = {"total_cards_received": 99, "purchased_skins": ["olesya"]}
    done, text = _get_skin_quest_progress(rich, "jack_sparrow")
    assert done is False
    assert "[0/1]" in text
    owned = {"total_cards_received": 0, "purchased_skins": ["olesya", "jack_sparrow"]}
    assert _get_skin_quest_progress(owned, "jack_sparrow")[0] is True


def test_quest_progress_anubis_requires_sections():
    # VK-правда: уровень 5 без всех 9 разделов не засчитывается
    user = {
        "rituals_count": 1000,
        "readings_history": [{"section": "sex"}],
    }
    done, _ = _get_skin_quest_progress(user, "anubis")
    assert done is False


def test_personas_payload_reads_counters_from_db_row():
    # Счётчики живут в Supabase-строке аккаунта (VK/TG-бот их наполняют) -
    # TMA просто читает готовую строку: квесты завершены сразу в payload
    user = {
        "tg_id": 123456,
        "account_id": "acc-1",
        "active_skin": "olesya",
        "purchased_skins": ["olesya"],
        "dreams_analyzed_count": 10,
        "compatibility_partners_count": 3,
        "active_referrals_count": 5,
        "rituals_count": 30,
        "tags": ["выход-из-кризиса", "свобода"],
    }
    personas = {p["key"]: p for p in _build_personas_payload(user)}
    for key in ("pythia", "freud", "fluffy", "ai_mom", "honest_oracle"):
        assert personas[key]["quest_completed"] is True, key
        assert personas[key]["action"] == "claim", key
        assert personas[key]["quest_percent"] == 100, key


@pytest.mark.asyncio
async def test_save_generated_tags_merges_into_db():
    # Генерации TMA теперь пишут теги юзеру (как VK), иначе honest_oracle
    # в чистом TMA никогда не рос
    fresh = {"tg_id": 123456, "tags": ["выход-из-кризиса"]}
    with (
        patch("bots.tg.tma_api.extract_tags", new=AsyncMock(return_value=["свобода", "выход-из-кризиса"])),
        patch("bots.tg.tma_api.get_user_by_tg", new=AsyncMock(return_value=fresh)),
        patch("bots.tg.tma_api.update_tg_user", new=AsyncMock(return_value=fresh)) as mock_update,
    ):
        await _save_generated_tags_bg(123456, "Текст разбора")
    mock_update.assert_awaited_once()
    updates = mock_update.await_args.args[1]
    assert updates == {"tags": ["выход-из-кризиса", "свобода"]}


def test_quest_progress_cleopatra_counts_activated_not_purchased():
    # VK-правда: counted_skins (когда-либо активированные), не длина purchased
    user = {
        "birth_date": "01.01.1990",
        "birth_city": "Москва",
        "purchased_skins": ["olesya", "sheps_alex", "messing", "rasputin", "guzeeva"],
        "purchased_sections": {"counted_skins": ["olesya", "rasputin"]},
        "used_skins_count": 2,
    }
    done, text = _get_skin_quest_progress(user, "cleopatra")
    assert done is False  # активировано только 2, хоть куплено 5
    assert "[2/3]" in text

    user2 = {**user, "purchased_sections": {"counted_skins": ["olesya", "rasputin", "guzeeva"]}, "used_skins_count": 3}
    assert _get_skin_quest_progress(user2, "cleopatra")[0] is True
