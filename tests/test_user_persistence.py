"""Контракт persistence без сети, Redis и реальных учётных данных."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest
from loguru import logger

import database.core as core
import database.users as users


VK_ID = 987654321
PRIVATE = "private-name@example.test"
TOKEN = "stub-not-" + "a-real-key"
ROW = {"vk_id": VK_ID, "first_name": PRIVATE, "balance": 725}


def response(status, data=None, *, error=None):
    result = MagicMock(status=status)
    result.json = AsyncMock(return_value=data, side_effect=error)
    result.text = AsyncMock(return_value=PRIVATE)
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=result)
    context.__aexit__ = AsyncMock(return_value=False)
    return context, result


@pytest.fixture
def storage(monkeypatch):
    session = MagicMock(closed=False)
    for module in (core, users):
        monkeypatch.setattr(module, "URL", "https://storage.example.test")
        monkeypatch.setattr(module, "KEY", TOKEN)
        monkeypatch.setattr(module, "HEADERS", {"Authorization": f"Bearer {TOKEN}"})
        monkeypatch.setattr(module, "TABLE_NAME", "vk_esoteric_users")
    monkeypatch.setattr(core, "session", session)
    monkeypatch.setattr(core, "_user_cache", {})
    monkeypatch.setattr(core, "_background_tasks", set())
    messages = []
    sink = logger.add(messages.append, format="{message}")
    yield SimpleNamespace(session=session, messages=messages)
    logger.remove(sink)
    # Ни одна функция не должна оставлять чувствительные данные в логах.
    logs = "".join(str(message) for message in messages)
    for secret in (str(VK_ID), PRIVATE, TOKEN, "Bearer", "storage.example.test"):
        assert secret not in logs


def logs(storage):
    return "".join(str(message) for message in storage.messages)


@pytest.mark.parametrize("strict", [False, True])
async def test_get_empty_is_not_found(storage, strict):
    context, result = response(200, [])
    storage.session.get.return_value = context
    assert await core.get_user(VK_ID, strict=strict) is None
    result.json.assert_awaited_once()
    assert VK_ID not in core._user_cache
    assert not storage.messages


async def test_get_caches_profile_but_strict_refreshes(storage):
    context, _ = response(200, [ROW.copy()])
    storage.session.get.return_value = context
    assert await core.get_user(VK_ID) == ROW
    assert await core.get_user(VK_ID) == ROW
    storage.session.get.assert_called_once()

    fresh = {**ROW, "balance": 900}
    context, _ = response(200, [fresh])
    storage.session.get.return_value = context
    assert await core.get_user(VK_ID, strict=True) == fresh
    assert storage.session.get.call_count == 2
    assert core._local_cache_get(VK_ID) == fresh


async def test_strict_empty_clears_stale_cache(storage):
    core._local_cache_put(VK_ID, ROW.copy())
    context, _ = response(200, [])
    storage.session.get.return_value = context
    assert await core.get_user(VK_ID, strict=True) is None
    assert VK_ID not in core._user_cache


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("missing", ["URL", "KEY", "TABLE_NAME", "session", "closed"])
async def test_get_unavailable_configuration_or_session(storage, monkeypatch, strict, missing):
    core._local_cache_put(VK_ID, ROW.copy())
    if missing == "closed":
        storage.session.closed = True
    else:
        monkeypatch.setattr(core, missing, None if missing == "session" else "")
    if strict:
        with pytest.raises(core.UserStorageError) as error:
            await core.get_user(VK_ID, strict=True)
        assert error.value.reason == ("session" if missing in ("session", "closed") else "configuration")
    else:
        assert await core.get_user(VK_ID) is None
    storage.session.get.assert_not_called()
    assert "failed" in logs(storage)


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("status,code", [(401, "PGRST301"), (403, "42501"), (429, None), (500, "XX000"), (204, None)])
async def test_get_http_errors_are_not_absence(storage, strict, status, code):
    context, result = response(status, {"code": code, "message": PRIVATE, "details": TOKEN})
    storage.session.get.return_value = context
    if strict:
        with pytest.raises(core.UserStorageError) as error:
            await core.get_user(VK_ID, strict=True)
        assert error.value.reason == "http"
        assert error.value.status == status
        assert error.value.code == code
        assert PRIVATE not in str(error.value)
    else:
        assert await core.get_user(VK_ID) is None
    assert f"status={status}" in logs(storage)
    assert f"code={code}" in logs(storage)
    result.text.assert_not_awaited()
    assert VK_ID not in core._user_cache


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("data", [None, {}, "", False, 0, [None], [1], [{}], [{"vk_id": -1}], [ROW, ROW]])
async def test_get_invalid_response_is_not_absence(storage, strict, data):
    context, _ = response(200, data)
    storage.session.get.return_value = context
    if strict:
        with pytest.raises(core.UserStorageError, match="invalid_response"):
            await core.get_user(VK_ID, strict=True)
    else:
        assert await core.get_user(VK_ID) is None
    assert "invalid_response" in logs(storage)
    assert VK_ID not in core._user_cache


@pytest.mark.parametrize("strict", [False, True])
async def test_get_invalid_json(storage, strict):
    context, _ = response(200, error=ValueError(f"{PRIVATE} {TOKEN}"))
    storage.session.get.return_value = context
    if strict:
        with pytest.raises(core.UserStorageError, match="invalid_response"):
            await core.get_user(VK_ID, strict=True)
    else:
        assert await core.get_user(VK_ID) is None
    assert "status=200" in logs(storage)


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("error_type", [aiohttp.ClientConnectionError, asyncio.TimeoutError, RuntimeError])
async def test_get_transport_errors(storage, strict, error_type):
    storage.session.get.side_effect = error_type(f"{PRIVATE} {TOKEN}")
    if strict:
        with pytest.raises(core.UserStorageError, match="transport"):
            await core.get_user(VK_ID, strict=True)
    else:
        assert await core.get_user(VK_ID) is None
    assert "transport" in logs(storage)


async def test_get_context_entry_failure(storage):
    context, _ = response(200, [ROW])
    context.__aenter__.side_effect = aiohttp.ClientConnectionError(PRIVATE)
    storage.session.get.return_value = context
    with pytest.raises(core.UserStorageError, match="transport"):
        await core.get_user(VK_ID, strict=True)


@pytest.mark.parametrize("strict", [False, True])
async def test_get_malformed_http_error_body(storage, strict):
    context, result = response(502, error=ValueError(PRIVATE))
    storage.session.get.return_value = context
    if strict:
        with pytest.raises(core.UserStorageError) as error:
            await core.get_user(VK_ID, strict=True)
        assert error.value.status == 502
        assert error.value.code is None
    else:
        assert await core.get_user(VK_ID) is None
    assert "status=502 code=None" in logs(storage)
    result.text.assert_not_awaited()


@pytest.mark.parametrize("strict", [False, True])
async def test_legacy_bonus_migration_remains_compatible(storage, monkeypatch, strict):
    context, _ = response(200, [{**ROW, "balance": 50, "bonuses": 25}])
    storage.session.get.return_value = context
    update = AsyncMock()
    monkeypatch.setattr(users, "update_user", update)
    user = await core.get_user(VK_ID, strict=strict)
    assert user["balance"] == 525
    assert "bonuses" not in user
    tasks = tuple(core._background_tasks)
    assert tasks
    await asyncio.gather(*tasks)
    update.assert_awaited_once_with(VK_ID, {"balance": 525, "bonuses": None})
    assert VK_ID not in core._user_cache


@pytest.mark.parametrize("strict", [False, True])
async def test_invalid_bonus_migration_response(storage, strict):
    context, _ = response(200, [{**ROW, "bonuses": PRIVATE}])
    storage.session.get.return_value = context
    if strict:
        with pytest.raises(core.UserStorageError, match="invalid_response"):
            await core.get_user(VK_ID, strict=True)
    else:
        assert await core.get_user(VK_ID) is None
    assert not core._background_tasks


@pytest.mark.parametrize("status", [200, 201])
@pytest.mark.parametrize("first_name", ["", PRIVATE])
async def test_create_minimal_payload_and_refresh_cache(storage, status, first_name):
    core._local_cache_put(VK_ID, {**ROW, "balance": -1})
    context, _ = response(status, [ROW.copy()])
    storage.session.post.return_value = context
    assert await users.create_user(VK_ID, first_name) == ROW
    storage.session.post.assert_called_once_with(
        "https://storage.example.test/rest/v1/vk_esoteric_users",
        headers={"Authorization": f"Bearer {TOKEN}", "Prefer": "return=representation"},
        json={"vk_id": VK_ID, "first_name": first_name},
    )
    assert core._local_cache_get(VK_ID) == ROW
    storage.session.patch.assert_not_called()


async def test_create_default_first_name(storage):
    context, _ = response(201, [ROW.copy()])
    storage.session.post.return_value = context
    assert await users.create_user(VK_ID) == ROW
    assert storage.session.post.call_args.kwargs["json"] == {"vk_id": VK_ID, "first_name": ""}


async def test_duplicate_create_recovers_with_strict_get_without_balance_reset(storage, monkeypatch):
    core._local_cache_put(VK_ID, {**ROW, "balance": 50})
    post_context, _ = response(409, {"code": "23505", "message": PRIVATE, "details": TOKEN})
    get_context, _ = response(200, [ROW.copy()])
    storage.session.post.return_value = post_context
    storage.session.get.return_value = get_context
    strict_get = AsyncMock(wraps=core.get_user)
    monkeypatch.setattr(core, "get_user", strict_get)

    assert await users.create_user(VK_ID, PRIVATE) == ROW
    strict_get.assert_awaited_once_with(VK_ID, strict=True)
    storage.session.get.assert_called_once()
    storage.session.post.assert_called_once()
    assert storage.session.post.call_args.kwargs["json"] == {"vk_id": VK_ID, "first_name": PRIVATE}
    assert "resolution=" not in storage.session.post.call_args.kwargs["headers"]["Prefer"]
    storage.session.patch.assert_not_called()
    assert core._local_cache_get(VK_ID)["balance"] == 725
    assert "status=409 code=23505" in logs(storage)


@pytest.mark.parametrize("get_status,get_data", [(200, []), (503, {"code": "PGRST000"}), (200, {})])
async def test_duplicate_recovery_failure_never_retries_write(storage, get_status, get_data):
    post_context, _ = response(409, {"code": "23505"})
    get_context, _ = response(get_status, get_data)
    storage.session.post.return_value = post_context
    storage.session.get.return_value = get_context
    assert await users.create_user(VK_ID, PRIVATE) is None
    storage.session.get.assert_called_once()
    storage.session.post.assert_called_once()
    storage.session.patch.assert_not_called()


@pytest.mark.parametrize("status,code", [(400, "PGRST204"), (401, "PGRST301"), (403, "42501"), (409, "23503"), (400, "23505"), (500, "XX000"), (202, None)])
async def test_create_http_failure_logs_status_and_code(storage, status, code):
    core._local_cache_put(VK_ID, ROW.copy())
    context, result = response(status, {"code": code, "message": PRIVATE, "details": TOKEN})
    storage.session.post.return_value = context
    assert await users.create_user(VK_ID, PRIVATE) is None
    assert f"status={status} code={code}" in logs(storage)
    assert core._local_cache_get(VK_ID) == ROW
    storage.session.get.assert_not_called()
    result.text.assert_not_awaited()


@pytest.mark.parametrize("data,error", [([], None), ({}, None), ([None], None), (None, ValueError(PRIVATE))])
async def test_create_invalid_success_response_invalidates_cache(storage, data, error):
    core._local_cache_put(VK_ID, ROW.copy())
    context, _ = response(201, data, error=error)
    storage.session.post.return_value = context
    assert await users.create_user(VK_ID, PRIVATE) is None
    assert VK_ID not in core._user_cache
    assert "invalid_response status=201" in logs(storage)


@pytest.mark.parametrize("status", [200, 204])
@pytest.mark.parametrize("invalidate_cache", [True, False])
async def test_patch_success_invalidates_local_cache(storage, status, invalidate_cache):
    core._local_cache_put(VK_ID, ROW.copy())
    updated = {**ROW, "first_name": "updated"}
    context, result = response(status, [updated])
    storage.session.patch.return_value = context
    if status == 204:
        get_context, _ = response(200, [updated])
        storage.session.get.return_value = get_context
    actual = await users.update_user(VK_ID, {"first_name": "updated"}, invalidate_cache=invalidate_cache)
    if status == 204 and not invalidate_cache:
        assert actual == ROW
    else:
        assert actual == updated
    if invalidate_cache:
        assert VK_ID not in core._user_cache
    else:
        assert core._local_cache_get(VK_ID) == ROW
    if status == 204 and invalidate_cache:
        result.json.assert_not_awaited()
        storage.session.get.assert_called_once()
    elif status == 204:
        result.json.assert_not_awaited()
        storage.session.get.assert_not_called()
    else:
        result.json.assert_awaited_once()
        storage.session.get.assert_not_called()
    storage.session.patch.assert_called_once_with(
        f"https://storage.example.test/rest/v1/vk_esoteric_users?vk_id=eq.{VK_ID}",
        headers={"Authorization": f"Bearer {TOKEN}", "Prefer": "return=representation"},
        json={"first_name": "updated"},
    )
    assert not storage.messages


@pytest.mark.parametrize("status,code", [(400, "PGRST204"), (401, "PGRST301"), (403, "42501"), (409, "23505"), (500, "XX000")])
async def test_patch_failure_logs_and_preserves_cache(storage, status, code):
    core._local_cache_put(VK_ID, ROW.copy())
    context, result = response(status, {"code": code, "message": PRIVATE, "details": TOKEN})
    storage.session.patch.return_value = context
    assert await users.update_user(VK_ID, {"first_name": PRIVATE}) is None
    assert core._local_cache_get(VK_ID) == ROW
    assert f"status={status} code={code}" in logs(storage)
    result.text.assert_not_awaited()


@pytest.mark.parametrize("data,error", [([], None), ({}, None), ([None], None), (None, ValueError(PRIVATE))])
async def test_patch_success_invalidates_before_parsing(storage, data, error):
    core._local_cache_put(VK_ID, ROW.copy())
    context, _ = response(200, data, error=error)
    storage.session.patch.return_value = context
    assert await users.update_user(VK_ID, {"first_name": PRIVATE}) is None
    assert VK_ID not in core._user_cache
    if data != []:
        assert "invalid_response status=200" in logs(storage)


@pytest.mark.parametrize("operation,method", [(users.create_user, "post"), (users.update_user, "patch")])
@pytest.mark.parametrize("failure", ["configuration", "session", "closed", "transport"])
async def test_write_unavailable_storage_is_logged(storage, monkeypatch, operation, method, failure):
    core._local_cache_put(VK_ID, ROW.copy())
    if failure == "configuration":
        monkeypatch.setattr(users, "KEY", "")
    elif failure == "session":
        monkeypatch.setattr(core, "session", None)
    elif failure == "closed":
        storage.session.closed = True
    else:
        getattr(storage.session, method).side_effect = aiohttp.ClientConnectionError(f"{PRIVATE} {TOKEN}")
    argument = PRIVATE if method == "post" else {"first_name": PRIVATE}
    assert await operation(VK_ID, argument) is None
    assert ("session" if failure == "closed" else failure) in logs(storage)
    assert core._local_cache_get(VK_ID) == ROW


@pytest.mark.parametrize("method", ["get", "post", "patch"])
@pytest.mark.parametrize("error_data", [[], None, {"code": PRIVATE}, {"code": TOKEN}, {"code": "23505\n"}, {"code": ["23505"]}])
async def test_untrusted_error_codes_are_not_logged(storage, method, error_data):
    context, _ = response(400, error_data)
    getattr(storage.session, method).return_value = context
    if method == "get":
        with pytest.raises(core.UserStorageError) as error:
            await core.get_user(VK_ID, strict=True)
        assert error.value.code is None
    elif method == "post":
        assert await users.create_user(VK_ID, PRIVATE) is None
    else:
        assert await users.update_user(VK_ID, {"first_name": PRIVATE}) is None
    assert "status=400 code=None" in logs(storage)


@pytest.mark.parametrize("method", ["get", "post", "patch"])
async def test_cancellation_is_not_swallowed(storage, method):
    getattr(storage.session, method).side_effect = asyncio.CancelledError()
    with pytest.raises(asyncio.CancelledError):
        if method == "get":
            await core.get_user(VK_ID, strict=True)
        elif method == "post":
            await users.create_user(VK_ID, PRIVATE)
        else:
            await users.update_user(VK_ID, {"first_name": PRIVATE})
