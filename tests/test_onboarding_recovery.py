import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from modules import registration
from modules.payments.callbacks import _message_event_handler_wrapped


class StartMessage:
    def __init__(self, text="Начать", payload=None):
        self.from_id = 123456
        self.peer_id = 123456
        self.conversation_message_id = 42
        self.text = text
        self.payload = payload
        self.attachments = []
        self.fwd_messages = []
        self.reply_message = None
        self.ref = None
        self.answer = AsyncMock()


def vk_user():
    return SimpleNamespace(first_name="Новый", sex=2, bdate="", city=None)


def profile(**updates):
    user = {
        "vk_id": 123456,
        "first_name": "Новый",
        "is_registered": False,
        "purchased_sections": {},
    }
    user.update(updates)
    return user


def test_start_command_accepts_whitespace_and_both_payload_formats():
    assert registration.is_start_command(StartMessage(text="  Начать  "))
    assert registration.is_start_command(
        StartMessage(text="", payload=json.dumps({"command": "start"}))
    )
    assert registration.is_start_command(
        StartMessage(text="", payload=json.dumps({"cmd": "start"}))
    )
    assert not registration.is_start_command(StartMessage(text="помощь"))


@pytest.mark.asyncio
async def test_start_does_not_show_welcome_when_profile_creation_fails():
    message = StartMessage()
    api = SimpleNamespace(
        users=SimpleNamespace(get=AsyncMock(return_value=[vk_user()])),
        messages=SimpleNamespace(send=AsyncMock()),
    )
    with (
        patch("modules.registration.bot.api", api),
        patch("modules.registration.start_dynamic_typing", new_callable=AsyncMock),
        patch("modules.registration.stop_dynamic_typing", new_callable=AsyncMock),
        patch("modules.registration.get_last_bot_msg", new_callable=AsyncMock, return_value=None),
        patch("modules.registration.asyncio.sleep", new_callable=AsyncMock),
        patch("modules.registration.acquire_lock", new_callable=AsyncMock, return_value=True),
        patch("modules.registration.release_lock", new_callable=AsyncMock),
        patch("modules.registration.bot.api.users.get", new_callable=AsyncMock, return_value=[vk_user()]),
        patch("modules.registration.bot.api.messages.send", new_callable=AsyncMock) as send,
        patch("modules.registration.get_user", new_callable=AsyncMock, side_effect=[None, None]),
        patch("modules.registration.create_user", new_callable=AsyncMock, return_value=None),
        patch("modules.registration.update_user", new_callable=AsyncMock) as update_user,
        patch("modules.registration.set_user_state", new_callable=AsyncMock) as set_state,
    ):
        await registration.start_handler(message)

    send.assert_not_awaited()
    update_user.assert_not_awaited()
    set_state.assert_not_awaited()
    assert "не могу надежно сохранить" in message.answer.await_args.args[0]


@pytest.mark.asyncio
async def test_start_sets_onboarding_state_only_after_profile_is_persisted():
    message = StartMessage()
    created = profile()
    persisted = profile(purchased_sections={"first_name": "Новый", "sex_val": 2})
    api = SimpleNamespace(
        users=SimpleNamespace(get=AsyncMock(return_value=[vk_user()])),
        messages=SimpleNamespace(send=AsyncMock(return_value=100)),
    )

    with (
        patch("modules.registration.bot.api", api),
        patch("modules.registration.start_dynamic_typing", new_callable=AsyncMock),
        patch("modules.registration.stop_dynamic_typing", new_callable=AsyncMock),
        patch("modules.registration.get_last_bot_msg", new_callable=AsyncMock, return_value=None),
        patch("modules.registration.asyncio.sleep", new_callable=AsyncMock),
        patch("modules.registration.acquire_lock", new_callable=AsyncMock, return_value=True),
        patch("modules.registration.release_lock", new_callable=AsyncMock),
        patch("modules.registration.bot.api.users.get", new_callable=AsyncMock, return_value=[vk_user()]),
        patch("modules.registration.bot.api.messages.send", new_callable=AsyncMock, return_value=100) as send,
        patch("modules.registration.upload_local_photo", new_callable=AsyncMock, return_value="photo1_1"),
        patch("modules.registration.extract_msg_id", return_value=100),
        patch("modules.registration.get_user", new_callable=AsyncMock, side_effect=[None, None]),
        patch("modules.registration.create_user", new_callable=AsyncMock, return_value=created),
        patch("modules.registration.update_user", new_callable=AsyncMock, return_value=persisted),
        patch("database.add_event", new_callable=AsyncMock),
        patch("modules.registration.set_last_bot_msg", new_callable=AsyncMock),
        patch("modules.registration.set_user_state", new_callable=AsyncMock) as set_state,
    ):
        await registration.start_handler(message)

    send.assert_awaited_once()
    set_state.assert_awaited_once_with(123456, "onboarding_skin_selection")
    message.answer.assert_not_awaited()


@pytest.mark.asyncio
async def test_confirmation_keeps_fsm_when_database_update_fails():
    user = profile()
    state = {
        "step": "confirm_data",
        "date": "15.04.1990",
        "time": "12:00",
        "city": "Москва",
    }
    event = {
        "object": {
            "user_id": 123456,
            "peer_id": 123456,
            "event_id": "confirm-failure-1",
            "payload": {"cmd": "confirm_registration"},
            "conversation_message_id": 42,
        }
    }

    redis = AsyncMock()
    with (
        patch("cache.check_and_mark_event_seen", return_value=True),
        patch("modules.payments.callbacks.bot.api.messages.send_message_event_answer", new_callable=AsyncMock),
        patch("modules.payments.callbacks.get_user", new_callable=AsyncMock, return_value=user),
        patch("modules.payments.callbacks.get_fsm_step", new_callable=AsyncMock, return_value=state),
        patch("modules.payments.callbacks.update_user", new_callable=AsyncMock, return_value=None),
        patch("modules.payments.callbacks.set_user_state", new_callable=AsyncMock) as set_state,
        patch("modules.payments.callbacks.safe_edit", new_callable=AsyncMock) as safe_edit,
        patch("modules.payments.callbacks.redis_client", redis),
        patch("modules.payments.callbacks.acquire_lock", new_callable=AsyncMock, return_value=True),
        patch("modules.payments.callbacks.release_lock", new_callable=AsyncMock),
        patch("modules.registration.send_onboarding_teaser", new_callable=AsyncMock) as teaser,
        patch("cache.set_temp_birth_data", new_callable=AsyncMock),
    ):
        await _message_event_handler_wrapped(event)

    assert not any(call.args == (123456, "") for call in set_state.await_args_list)
    assert "не сохранился" in safe_edit.await_args_list[-1].kwargs["message"]
    teaser.assert_not_awaited()


@pytest.mark.asyncio
async def test_start_bypasses_unfinished_scenario_handlers():
    from unittest.mock import Mock
    from modules.middlewares import ThrottleMiddleware

    middleware = SimpleNamespace(event=StartMessage(), stop=Mock())
    with (
        patch("modules.middlewares.get_user", new_callable=AsyncMock, return_value=None),
        patch("modules.middlewares.get_user_state", new_callable=AsyncMock) as state,
        patch("modules.registration.start_handler", new_callable=AsyncMock) as start,
    ):
        await ThrottleMiddleware.pre(middleware)

    start.assert_awaited_once_with(middleware.event)
    state.assert_not_awaited()
    middleware.stop.assert_called_once_with("Start handled")


@pytest.mark.asyncio
async def test_retry_button_routes_registered_user_to_start():
    event = {"object": {
        "user_id": 123456, "peer_id": 123456, "event_id": "start-retry",
        "payload": {"cmd": "start"}, "conversation_message_id": 42,
    }}
    with (
        patch("cache.check_and_mark_event_seen", return_value=True),
        patch("modules.payments.callbacks.bot.api.request", new_callable=AsyncMock, return_value={"response": 1}),
        patch("modules.payments.callbacks.get_user", new_callable=AsyncMock, return_value=profile(is_registered=True)),
        patch("modules.registration.start_handler", new_callable=AsyncMock) as start,
    ):
        await _message_event_handler_wrapped(event)

    start.assert_awaited_once()
    assert callable(start.await_args.args[0].answer)


@pytest.mark.asyncio
async def test_start_does_not_start_typing_when_lock_is_busy():
    message = StartMessage()
    with (
        patch("modules.registration.get_user", new_callable=AsyncMock, return_value=None),
        patch("modules.registration.acquire_lock", new_callable=AsyncMock, return_value=False),
        patch("modules.registration.start_dynamic_typing", new_callable=AsyncMock) as start_typing,
        patch("modules.registration.release_lock", new_callable=AsyncMock) as release,
    ):
        await registration.start_handler(message)

    start_typing.assert_not_awaited()
    release.assert_not_awaited()


@pytest.mark.asyncio
async def test_show_storage_error_ignores_vk_901_permission_error():
    class VK901Error(Exception):
        code = 901

    message = StartMessage()
    message.answer = AsyncMock(side_effect=VK901Error("Can't send messages for users without permission"))
    with patch("modules.registration.stop_dynamic_typing", new_callable=AsyncMock):
        await registration._show_storage_error(message)


@pytest.mark.asyncio
async def test_dynamic_typing_does_not_spam_on_repeated_edit_failures():
    from modules.utils import ui

    send = AsyncMock(side_effect=[101, 102, 103])
    edit = AsyncMock(side_effect=RuntimeError("edit failed"))
    set_activity = AsyncMock()
    api = SimpleNamespace(
        messages=SimpleNamespace(send=send, edit=edit, set_activity=set_activity)
    )

    with (
        patch("modules.utils.ui.asyncio.sleep", new_callable=AsyncMock),
        patch("modules.utils.ui.set_last_bot_msg", new_callable=AsyncMock),
        patch("modules.utils.ui.stop_dynamic_typing", new_callable=AsyncMock),
    ):
        task = await ui.start_dynamic_typing(api, 123456)
        await task

    # 1 initial send + at most 1 fallback send before stopping on repeated edit failure
    assert send.await_count == 2

