import json
from ai.logic import clean_ai_json

def test_clean_ai_json_valid():
    raw = '{"text": "Hello"}'
    assert json.loads(clean_ai_json(raw)) == {"text": "Hello"}

def test_clean_ai_json_markdown():
    raw = '```json\n{"text": "Hello"}\n```'
    assert json.loads(clean_ai_json(raw)) == {"text": "Hello"}

def test_clean_ai_json_repair_missing_brace():
    raw = '{"text": "Hello"'
    cleaned = clean_ai_json(raw)
    assert cleaned.endswith('}')
    assert json.loads(cleaned) == {"text": "Hello"}

def test_clean_ai_json_repair_missing_quote_and_brace():
    raw = '{"text": "Hello'
    cleaned = clean_ai_json(raw)
    assert cleaned.endswith('"}')
    assert json.loads(cleaned) == {"text": "Hello"}

def test_clean_ai_json_repair_nested_array():
    raw = '{"facts": ["one", "two"'
    cleaned = clean_ai_json(raw)
    assert json.loads(cleaned) == {"facts": ["one", "two"]}

def test_clean_ai_json_with_garbage():
    raw = 'Some text before {"text": "Hello"} and after'
    assert json.loads(clean_ai_json(raw)) == {"text": "Hello"}

def test_clean_ai_json_incomplete_array():
    raw = '["item1", "item2"'
    cleaned = clean_ai_json(raw)
    assert json.loads(cleaned) == ["item1", "item2"]


def test_manual_extract_fields_missing_colon():
    # Прод-кейс 2026-12-10: модель не поставила ':' после ключа -
    # json.loads падает с Expecting ':' delimiter, раньше юзеру уходил
    # сырой JSON как текст разбора
    from ai.sections import _manual_extract_json_fields

    raw = '{"text": "Разбор готов\\nвторая строка", "eye_color" "карие"}'
    fields = _manual_extract_json_fields(raw)
    assert fields["text"] == "Разбор готов\nвторая строка"
    assert fields["eye_color"] == "карие"


def test_manual_extract_fields_truncated_string():
    from ai.sections import _manual_extract_json_fields

    raw = '{"text": "Обрезанный разбор без закрывающей кавычки'
    fields = _manual_extract_json_fields(raw)
    assert fields["text"] == "Обрезанный разбор без закрывающей кавычки"


def test_manual_extract_fields_on_garbage_returns_empty():
    from ai.sections import _manual_extract_json_fields

    assert _manual_extract_json_fields("просто текст без json") == {}
    assert _manual_extract_json_fields("") == {}
