import asyncio
import inspect

import pytest

from ai import sections as ai_sections
from bots.tg.handlers import mystic, services, skins_grimoire, tarot_spreads


def test_normalize_card_id_resolves_name_and_digits():
    assert tarot_spreads._normalize_card_id("24") == "24"
    assert tarot_spreads._normalize_card_id("Тройка Жезлов - Ожидание") == "24"
    assert tarot_spreads._normalize_card_id("Тройка Жезлов") == "24"


def test_extract_reading_text_handles_nested_dicts_and_lists():
    payload = {
        "star_code": "IGNORE",
        "tarot_arcana_analysis": {"intro": "Аркан указывает на рост."},
        "daily_affirmations": ["Я доверяю потоку.", "Путь открыт."],
    }
    text = services._extract_reading_text(payload)
    assert "Аркан указывает на рост." in text
    assert "Я доверяю потоку." in text
    assert "IGNORE" not in text


def test_skin_desc_returns_string_for_dict():
    desc = skins_grimoire._skin_desc("olesya")
    assert isinstance(desc, str)
    assert len(desc) > 0


def test_secret_art_section_theatrical_loader_no_message_id():
    src = inspect.getsource(mystic._run_secret_art_section)
    assert "TheatricalLoader(bot, chat_id)" in src
    assert "TheatricalLoader(bot, chat_id, message_id=" not in src


@pytest.mark.asyncio
async def test_generate_section_handles_empty_json_and_list(monkeypatch):
    async def fake_generate_text(*args, **kwargs):
        return "{}"

    monkeypatch.setattr(ai_sections, "generate_text", fake_generate_text)
    res = await ai_sections.generate_section(
        section="final",
        date="01.01.1990",
        time="12:00",
        city="Москва",
        skin="sheps_alex",
        return_json=True,
        purchased_skins=["olesya"],
    )
    assert res == {"text": "ERROR_AI_UNAVAILABLE"}

    async def fake_generate_list(*args, **kwargs):
        return '["Первый шаг", "Второй шаг"]'

    monkeypatch.setattr(ai_sections, "generate_text", fake_generate_list)
    res_list = await ai_sections.generate_section(
        section="final",
        date="01.01.1990",
        time="12:00",
        city="Москва",
        skin="Олеся Ивонченко",
        return_json=True,
        purchased_skins=["olesya"],
    )
    assert res_list == {"text": "Первый шаг\n\nВторой шаг"}


@pytest.mark.asyncio
async def test_generate_text_uses_direct_first_and_falls_back_to_proxy(monkeypatch):
    from ai import logic as ai_logic

    assert ai_logic.is_proxy_location_error(
        400,
        '{"error": {"code": 400, "message": "User location is not supported for the API use.", "status": "FAILED_PRECONDITION"}}',
    )
    assert not ai_logic.is_proxy_location_error(400, '{"error": {"message": "Invalid argument"}}')

    called_urls = []

    class FakeResp:
        def __init__(self, status, body, json_data=None):
            self.status = status
            self._body = body
            self._json = json_data
            self.headers = {"cf-ray": "test-FRA", "server": "cloudflare"}

        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def text(self):
            return self._body

        async def json(self):
            return self._json

    class FakeSession:
        def post(self, url, **kwargs):
            called_urls.append(url)
            if url.startswith(ai_logic.DIRECT_GEMINI_API_URL):
                return FakeResp(
                    400,
                    '{"error": {"code": 400, "message": "User location is not supported for the API use.", "status": "FAILED_PRECONDITION"}}',
                )
            return FakeResp(
                200,
                "",
                {"candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": '{"ok": true}'}]}}]},
            )

    async def fake_keys():
        return ["fake-key"]

    async def fake_cfg(*args, **kwargs):
        return "1"

    async def fake_slot(*args, **kwargs):
        return True

    monkeypatch.setattr(ai_logic, "proxy_url", "https://proxy.example")
    monkeypatch.setattr(ai_logic, "get_gemini_api_keys", fake_keys)
    monkeypatch.setattr(ai_logic, "get_system_config", fake_cfg)
    monkeypatch.setattr(ai_logic, "acquire_ai_slot", fake_slot)
    monkeypatch.setattr(ai_logic, "init_session", lambda: FakeSession())

    res = await ai_logic.generate_text("Нарисуй сигил", json_mode=True)
    assert res == '{"ok": true}'
    assert len(called_urls) == 2
    assert called_urls[0].startswith(ai_logic.DIRECT_GEMINI_API_URL + "/")
    assert called_urls[1].startswith("https://proxy.example/")


def test_sentry_filter_drops_cancelled_error_only():
    # Деплойный shutdown отменяет задачи - CancelledError не должен писаться
    # в Sentry как новая проблема (PYTHON-8P/8Q, 2026-12-10)
    from main_tg import _drop_cancelled_error

    cancelled_hint = {"exc_info": (asyncio.CancelledError, asyncio.CancelledError(), None)}
    assert _drop_cancelled_error({"exception": {"values": []}}, cancelled_hint) is None

    typed_event = {"exception": {"values": [{"type": "CancelledError"}]}}
    assert _drop_cancelled_error(typed_event, {}) is None

    real_event = {"exception": {"values": [{"type": "ValueError"}]}}
    real_hint = {"exc_info": (ValueError, ValueError("boom"), None)}
    assert _drop_cancelled_error(real_event, real_hint) is real_event
