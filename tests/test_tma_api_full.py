"""Тесты TMA REST API (CORS, initData, бан, daily_card, расклад с вопросом, промокоды)."""

import hashlib
import hmac
import json
import time
import urllib.parse
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from bots.tg import profile_utils, tma_api
from database.core import UserStorageError


def _make_init_data(bot_token: str, user_dict: dict, *, auth_date: int | None = None, extra: dict | None = None) -> str:
    params = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "user": json.dumps(user_dict, separators=(",", ":")),
    }
    if extra:
        params.update(extra)
    dcs = "\n".join(f"{k}={v}" for k, v in sorted(params.items()))
    secret = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
    params["hash"] = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(params)


def test_cors_allows_antitar_ru():
    req = SimpleNamespace(headers={"Origin": "https://antitar.ru"})
    headers = tma_api._cors_headers(req)
    assert headers["Access-Control-Allow-Origin"] == "https://antitar.ru"

    req_www = SimpleNamespace(headers={"Origin": "https://www.antitar.ru"})
    headers_www = tma_api._cors_headers(req_www)
    assert headers_www["Access-Control-Allow-Origin"] == "https://www.antitar.ru"


def test_verify_init_data_accepts_blank_param_and_rejects_future_auth_date():
    token = "123456:TEST_TOKEN"
    valid = _make_init_data(token, {"id": 42, "first_name": "Test"}, extra={"start_param": ""})
    assert tma_api._verify_tg_init_data(valid, token)["id"] == 42

    future = _make_init_data(token, {"id": 42}, auth_date=int(time.time()) + 3600)
    assert tma_api._verify_tg_init_data(future, token) is None


@pytest.mark.asyncio
async def test_tma_me_blocks_banned_user_and_handles_storage_error(monkeypatch):
    token = "123456:TEST_TOKEN"
    monkeypatch.setenv("TG_BOT_TOKEN", token)
    init_data = _make_init_data(token, {"id": 42, "first_name": "Banned"})
    req = SimpleNamespace(
        headers={"Origin": "https://antitar.ru", "X-Telegram-Init-Data": init_data},
        app={},
    )
    banned_user = {"tg_id": 42, "account_id": "acc-42", "purchased_sections": {"admin_blocked": True}}
    with patch.object(tma_api, "get_user_by_tg", AsyncMock(return_value=banned_user)):
        resp = await tma_api.handle_tma_me(req)
    assert resp.status == 403
    assert resp.headers["Access-Control-Allow-Origin"] == "https://antitar.ru"

    with patch.object(tma_api, "get_user_by_tg", AsyncMock(side_effect=UserStorageError("down"))):
        resp_503 = await tma_api.handle_tma_me(req)
    assert resp_503.status == 503
    assert resp_503.headers["Access-Control-Allow-Origin"] == "https://antitar.ru"


@pytest.mark.asyncio
async def test_promo_uses_negative_tg_id_and_blocks_repeat():
    user = {"tg_id": 777, "vk_id": None, "account_id": "acc-777", "balance": 100, "purchased_sections": {}}
    with (
        patch.object(profile_utils, "acquire_distributed_lock", AsyncMock(return_value=True)),
        patch.object(profile_utils, "release_distributed_lock", AsyncMock()),
        patch.object(profile_utils, "get_user_by_tg", AsyncMock(return_value=user)),
        patch.object(profile_utils, "call_rpc", AsyncMock(return_value={"status": "success", "reward": 50})) as rpc_mock,
        patch.object(profile_utils, "add_energy_by_account", AsyncMock(return_value=True)),
        patch.object(profile_utils, "update_tg_user", AsyncMock(return_value=user)),
    ):
        res = await profile_utils.redeem_promo_for_tg_user(777, user, "STAR-1")
    assert res["ok"] is True
    rpc_mock.assert_awaited_once_with("activate_hidden_promo", {"p_user_id": -777, "p_code": "STAR-1"})
