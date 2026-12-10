"""Мониторинг ТГ-бота: очередь алертов, дедуп, middleware журнала."""

import asyncio
import datetime
from types import SimpleNamespace

from aiogram.types import CallbackQuery, Chat, Message, User
from unittest.mock import AsyncMock, patch

import pytest

from bots.tg import monitoring


@pytest.fixture(autouse=True)
def _clean_state(monkeypatch):
    monkeypatch.setenv("TG_ADMIN_ID", "1, 2")
    monitoring._alert_seen.clear()
    while not monitoring._alert_queue.empty():
        monitoring._alert_queue.get_nowait()
    yield
    while not monitoring._alert_queue.empty():
        monitoring._alert_queue.get_nowait()


def _fake_user(id: int = 10, username: str = "u", is_bot: bool = False):
    return SimpleNamespace(id=id, username=username, is_bot=is_bot)


def test_admin_ids_parsed_from_env():
    assert monitoring.get_admin_ids() == [1, 2]


def test_queue_alert_without_admins_is_noop(monkeypatch):
    monkeypatch.setenv("TG_ADMIN_ID", "")
    monkeypatch.setenv("ADMIN_ID", "")
    monitoring.queue_alert("x")
    assert monitoring._alert_queue.empty()


def test_queue_alert_dedup_same_fingerprint():
    monitoring.queue_alert("a", fingerprint="fp")
    monitoring.queue_alert("b", fingerprint="fp")
    monitoring.queue_alert("c", fingerprint="other")
    assert monitoring._alert_queue.qsize() == 2


def test_queue_alert_dedup_expired():
    monitoring._alert_seen["fp"] = monitoring._now() - monitoring._ALERT_DEDUP_TTL - 1
    monitoring.queue_alert("a", fingerprint="fp")
    assert monitoring._alert_queue.qsize() == 1


def test_error_alert_is_escaped():
    text = monitoring._format_error_alert("h.py:1", "<b>x</b>")
    assert "&lt;b&gt;x&lt;/b&gt;" in text
    assert "🚨" in text


async def test_error_sink_skips_marked_records():
    record = SimpleNamespace(
        extra={"tg_no_alert": True}, name="m", function="f", line=1, message="boom"
    )
    monitoring._error_sink(SimpleNamespace(record=record))
    assert monitoring._alert_queue.empty()


async def test_worker_delivers_and_stops(monkeypatch):
    monkeypatch.setattr(monitoring.asyncio, "sleep", AsyncMock())
    monkeypatch.setattr(monitoring, "alerts_allowed", AsyncMock(return_value=True))
    sent = []

    async def send_message(chat_id, text, **kwargs):
        sent.append((chat_id, text))

    monitoring._bot = SimpleNamespace(send_message=send_message)
    monitoring._alert_queue.put_nowait("hello")
    monitoring._alert_queue.put_nowait(None)
    await monitoring._alert_worker()
    assert sent == [(1, "hello"), (2, "hello")]
    monitoring._bot = None


async def test_worker_survives_send_failure(monkeypatch):
    monkeypatch.setattr(monitoring.asyncio, "sleep", AsyncMock())
    monkeypatch.setattr(monitoring, "alerts_allowed", AsyncMock(return_value=True))
    calls = []

    async def send_message(chat_id, text, **kwargs):
        calls.append(chat_id)
        raise RuntimeError("blocked")

    monitoring._bot = SimpleNamespace(send_message=send_message)
    monitoring._alert_queue.put_nowait("hello")
    monitoring._alert_queue.put_nowait(None)
    await monitoring._alert_worker()
    assert calls == [1, 2]
    monitoring._bot = None


def _run_middleware(event):
    handler = AsyncMock()
    task = SimpleNamespace(add_done_callback=lambda cb: None)
    with patch.object(monitoring.asyncio, "create_task", return_value=task) as ct:
        asyncio.run(monitoring.ActivityMonitorMiddleware()(handler, event, {}))
    return handler, ct


def _tg_message(text: str = "/start", is_bot: bool = False) -> Message:
    return Message(
        message_id=1,
        date=datetime.datetime.now(datetime.timezone.utc),
        chat=Chat(id=10, type="private"),
        from_user=User(id=10, is_bot=is_bot, first_name="A", username="u"),
        text=text,
    )


def _coro(ct):
    return ct.call_args.args[0].cr_frame.f_locals.get("action")


def test_middleware_logs_message_and_passes_through():
    event = _tg_message()
    handler, ct = _run_middleware(event)
    handler.assert_awaited_once_with(event, {})
    ct.assert_called_once()


def test_middleware_ignores_bots():
    event = _tg_message(is_bot=True)
    handler, ct = _run_middleware(event)
    handler.assert_awaited_once()
    ct.assert_not_called()


def test_middleware_logs_callback():
    event = CallbackQuery(
        id="1",
        from_user=User(id=10, is_bot=False, first_name="A"),
        chat_instance="x",
        data="tg:menu",
    )
    handler, ct = _run_middleware(event)
    handler.assert_awaited_once()
    ct.assert_called_once()


def test_middleware_media_without_text():
    event = _tg_message(text=None).model_copy(
        update={"photo": [SimpleNamespace(file_id="f", file_unique_id="u")]}
    )
    handler, ct = _run_middleware(event)
    ct.assert_called_once()


def test_notify_new_user_dedup_by_lock():
    with patch.object(monitoring, "acquire_distributed_lock", new=AsyncMock(return_value=False)):
        asyncio.run(monitoring.notify_new_user(SimpleNamespace(), 5))
    assert monitoring._alert_queue.empty()


def test_notify_new_user_queues_alert():
    task = SimpleNamespace(add_done_callback=lambda cb: None)
    with (
        patch.object(monitoring, "acquire_distributed_lock", new=AsyncMock(return_value=True)),
        patch.object(monitoring, "get_user_count", new=AsyncMock(return_value=42)),
        patch.object(monitoring, "add_event", new=AsyncMock(return_value=True)) as ae,
        patch.object(monitoring.asyncio, "create_task", return_value=task),
    ):
        asyncio.run(monitoring.notify_new_user(SimpleNamespace(), 5, first_name="A<B", tg_username="u"))
    ae.assert_called_once()
    text = monitoring._alert_queue.get_nowait()
    assert "A&lt;B" in text and "42" in text and "<code>5</code>" in text


async def test_worker_skips_muted_admin(monkeypatch):
    monkeypatch.setattr(monitoring.asyncio, "sleep", AsyncMock())
    sent = []

    async def send_message(chat_id, text, **kwargs):
        sent.append(chat_id)

    async def allowed(admin_id):
        return admin_id != 2

    monkeypatch.setattr(monitoring, "alerts_allowed", allowed)
    monitoring._bot = SimpleNamespace(send_message=send_message)
    monitoring._alert_queue.put_nowait("hello")
    monitoring._alert_queue.put_nowait(None)
    await monitoring._alert_worker()
    assert sent == [1]
    monitoring._bot = None


def test_queue_full_counts_drop():
    monitoring._alert_queue = asyncio.Queue(maxsize=1)
    monitoring.queue_alert("a")
    monitoring.queue_alert("b")
    assert monitoring.monitor_stats()["queue_size"] == 1


async def test_ban_guard_blocks_flagged_user():
    event = _tg_message()
    handler = AsyncMock()
    profile = {"purchased_sections": {"admin_blocked": True}}
    with (
        patch.object(monitoring, "get_user_by_tg", AsyncMock(return_value=profile)),
        patch.object(monitoring.BanGuardMiddleware, "_reject", AsyncMock()) as reject_mock,
    ):
        await monitoring.BanGuardMiddleware()(handler, event, {})
    handler.assert_not_awaited()
    reject_mock.assert_awaited_once_with(event)


async def test_ban_guard_passes_normal_user():
    event = _tg_message()
    handler = AsyncMock()
    with patch.object(monitoring, "get_user_by_tg", AsyncMock(return_value={"purchased_sections": {}})):
        await monitoring.BanGuardMiddleware()(handler, event, {})
    handler.assert_awaited_once()


async def test_ban_guard_fails_open_on_storage_error():
    event = _tg_message()
    handler = AsyncMock()
    with patch.object(monitoring, "get_user_by_tg", AsyncMock(side_effect=RuntimeError("db down"))):
        await monitoring.BanGuardMiddleware()(handler, event, {})
    handler.assert_awaited_once()


async def test_events_queries_use_encoded_params(monkeypatch):
    import database.core as core
    import database.events as db_events

    captured = []

    class _FakeResp:
        status = 200
        headers = {"Content-Range": "0-0/17"}

        async def json(self):
            return [{"id": 1, "action": "tg_message"}]

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    class _FakeSession:
        def get(self, url, headers=None, params=None):
            captured.append((url, params))
            return _FakeResp()

    monkeypatch.setattr(db_events, "URL", "https://example.supabase.co")
    monkeypatch.setattr(db_events, "KEY", "test-key")
    monkeypatch.setattr(core, "session", _FakeSession())

    rows, total = await db_events.get_recent_events(limit=10, offset=5, user_id=42, action_prefix="tg_", hours=24)
    assert total == 17 and len(rows) == 1
    assert captured[0][0] == "https://example.supabase.co/rest/v1/events"
    assert captured[0][1]["user_id"] == "eq.42"
    assert captured[0][1]["action"] == "like.tg_*"
    assert captured[0][1]["created_at"].startswith("gte.")

    cnt = await db_events.count_events_since("tg_error", hours=24)
    assert cnt == 17
    assert captured[1][0] == "https://example.supabase.co/rest/v1/events"
    assert captured[1][1]["limit"] == "1"
    assert captured[1][1]["action"] == "like.tg_error*"


def test_event_row_has_no_duplicate_emoji():
    from bots.tg.handlers.admin import _event_row

    row = _event_row(
        {
            "created_at": "2026-12-08T10:00:00+00:00",
            "user_id": 12345,
            "action": "tg_message",
            "metadata": {"text": "привет"},
        }
    )
    assert row.count("💬") == 1
    # Приватность (решение владельца 2026-12): сырой текст не показываем
    # даже из старых строк журнала - только тип события
    assert "привет" not in row
