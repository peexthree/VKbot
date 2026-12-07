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
