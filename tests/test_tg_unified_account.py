"""Тесты единого аккаунта (VK + Telegram) и мультиплатформенных утилит cache/database."""

from unittest.mock import AsyncMock, patch

import pytest

import cache
import database.core as db_core
import database.users as db_users


def test_platform_key():
    assert cache.platform_key("tg", 12345) == "tg:12345"
    assert cache.platform_key("vk", 67890) == "vk:67890"


@pytest.mark.asyncio
async def test_link_token_roundtrip():
    store = {}

    async def fake_set(key, val, ex=None):
        store[key] = val
        return True

    async def fake_get(key):
        return store.get(key)

    async def fake_delete(key):
        store.pop(key, None)
        return 1

    with patch.object(cache.redis_client, "set", side_effect=fake_set), \
         patch.object(cache.redis_client, "get", side_effect=fake_get), \
         patch.object(cache.redis_client, "delete", side_effect=fake_delete):
        token = await cache.create_link_token(777888)
        assert isinstance(token, str) and len(token) > 8

        vk_id = await cache.consume_link_token(token)
        assert vk_id == 777888

        # Повторное использование того же токена невозможно
        assert await cache.consume_link_token(token) is None


@pytest.mark.asyncio
async def test_tg_file_id_cache():
    cache._tg_file_id_l1.clear()
    with patch.object(cache.redis_client, "set", new=AsyncMock(return_value=True)), \
         patch.object(cache.redis_client, "get", new=AsyncMock(return_value=None)):
        await cache.set_tg_file_id("cards/0.jpeg", "AgACAgIAAxkBAAI")
        assert await cache.get_tg_file_id("cards/0.jpeg") == "AgACAgIAAxkBAAI"


@pytest.mark.asyncio
async def test_link_tg_to_vk_merges_standalone_tg_account():
    vk_profile = {
        "account_id": "acc-vk-1",
        "vk_id": 1001,
        "tg_id": None,
        "balance": 120,
        "purchased_skins": ["olesya"],
        "unlocked_cards": {"0": 1},
        "birth_date": "01.01.1995",
        "is_registered": True,
    }
    tg_profile = {
        "account_id": "acc-tg-2",
        "vk_id": None,
        "tg_id": 9009,
        "balance": 50,
        "purchased_skins": ["olesya", "rasputin"],
        "unlocked_cards": {"1": 2},
        "birth_date": "",
        "is_registered": False,
    }

    captured_updates = {}

    async def fake_update_user(vk_id, updates, invalidate_cache=True):
        captured_updates.update(updates)
        return {**vk_profile, **updates}

    with patch.object(db_core, "get_user", new=AsyncMock(return_value=vk_profile)), \
         patch.object(db_core, "get_user_by_tg", new=AsyncMock(return_value=tg_profile)), \
         patch.object(db_users, "delete_tg_user", new=AsyncMock(return_value=True)) as mock_del, \
         patch.object(db_users, "update_user", side_effect=fake_update_user):
        res = await db_users.link_tg_to_vk_account(1001, 9009, tg_username="mystic_user")

    assert res["status"] == "linked"
    mock_del.assert_awaited_once_with(9009)
    assert captured_updates["tg_id"] == 9009
    assert captured_updates["tg_username"] == "mystic_user"
    assert captured_updates["balance"] == 170
    assert set(captured_updates["purchased_skins"]) == {"olesya", "rasputin"}
    assert captured_updates["unlocked_cards"] == {"0": 1, "1": 2}


@pytest.mark.asyncio
async def test_link_tg_to_vk_rejects_conflicting_accounts():
    vk_profile = {"vk_id": 1001, "tg_id": 5555}
    with patch.object(db_core, "get_user", new=AsyncMock(return_value=vk_profile)), \
         patch.object(db_core, "get_user_by_tg", new=AsyncMock(return_value=None)):
        res = await db_users.link_tg_to_vk_account(1001, 9009)
    assert res["status"] == "vk_already_linked_other"
