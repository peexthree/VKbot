import json
from unittest.mock import AsyncMock, patch
import pytest
from modules.payments.callbacks import _message_event_handler_wrapped


@pytest.mark.asyncio
async def test_button_clicks_always_send_snackbar_event_data():
    """Проверяет, что любые нажатия inline-кнопок (выбор карт, разделы, меню)
    ВСЕГДА получают sendMessageEventAnswer с event_data='{"type": "show_snackbar", ...}'.
    Это критично для снятия спиннера в VK Web / Desktop клиенте."""
    test_payloads = [
        {"spread_card": 7, "key": "love"},
        {"oracle_card": 3},
        {"cmd": "global_draw", "target": "card_of_day"},
        {"cmd": "global_cut", "target": "card_of_day"},
        {"cmd": "spread_cut", "key": "celtic_cross"},
        {"cmd": "oracle_cut"},
        {"cmd": "secret_arts_cat", "cat": "tarot_spreads"},
        {"cmd": "secret_arts_item", "key": "micro_insight"},
        {"cmd": "card_of_day_menu"},
        {"cmd": "profile_menu"},
        {"cmd": "settings_menu"},
        {"cmd": "guide"},
        {"cmd": "unknown_future_command"},
    ]

    mock_user = {
        "vk_id": 27260796,
        "is_registered": True,
        "active_skin": "olesya",
        "purchased_sections": {},
    }

    mock_redis = AsyncMock()
    mock_redis.get.return_value = None
    mock_redis.set.return_value = True

    for idx, payload in enumerate(test_payloads):
        event = {
            "object": {
                "user_id": 27260796,
                "peer_id": 27260796,
                "event_id": f"evt_spin_test_{idx}",
                "payload": payload,
                "conversation_message_id": 1000 + idx,
            }
        }

        with (
            patch("cache.check_and_mark_event_seen", return_value=True),
            patch("modules.payments.callbacks.bot.api.request", new_callable=AsyncMock, return_value={"response": 1}) as mock_vk_request,
            patch("modules.payments.callbacks.get_user", new_callable=AsyncMock, return_value=mock_user),
            patch("modules.payments.callbacks.acquire_lock", new_callable=AsyncMock, return_value=True),
            patch("modules.payments.callbacks.release_lock", new_callable=AsyncMock),
            patch("modules.utils.safe_edit", new_callable=AsyncMock),
            patch("modules.utils.ui.safe_edit", new_callable=AsyncMock),
            patch("modules.utils.ui.ghost_edit", new_callable=AsyncMock),
            patch("modules.tarot.spreads_logic.safe_edit", new_callable=AsyncMock),
            patch("modules.tarot.spreads_logic.get_fsm_step", new_callable=AsyncMock, return_value={"step": "spread_draw", "spread_key": "love", "cards_count": 3, "pool": [7, 8, 9]}),
            patch("modules.payments.callbacks.get_fsm_step", new_callable=AsyncMock, return_value={"step": "spread_draw", "spread_key": "love", "cards_count": 3, "pool": [7, 8, 9]}),
            patch("modules.payments.callbacks.set_user_state", new_callable=AsyncMock),
            patch("modules.payments.callbacks.upload_local_photo", new_callable=AsyncMock, return_value="photo1_1"),
            patch("modules.tarot.spreads_logic.upload_local_photo", new_callable=AsyncMock, return_value="photo1_1"),
        ):
            await _message_event_handler_wrapped(event)

        answer_calls = [
            c for c in mock_vk_request.call_args_list
            if c.args and c.args[0] == "messages.sendMessageEventAnswer"
        ]
        assert len(answer_calls) == 1, f"Failed answer call count for payload {payload}: {answer_calls}"
        params = answer_calls[0].args[1]
        assert "event_data" in params, f"Missing event_data for payload {payload}"
        event_data_raw = params["event_data"]
        assert event_data_raw is not None, f"event_data is None for payload {payload}"

        parsed = json.loads(event_data_raw)
        assert parsed.get("type") == "show_snackbar"
        assert len(parsed.get("text", "")) > 0, f"Empty text in snackbar for payload {payload}"

