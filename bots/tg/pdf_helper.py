"""Безопасный загрузчик генератора PDF и констант без импорта vkbottle."""

import asyncio
import datetime
import importlib.util
import os
import tempfile
from typing import Any, Optional

from aiogram import Bot
from aiogram.types import FSInputFile
from loguru import logger

_pdf_semaphore = asyncio.Semaphore(1)
_pdf_mod: Any = None
_consts_mod: Any = None


def _load_module_direct(name: str, rel_path: str) -> Any:
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    full_path = os.path.join(root, rel_path)
    spec = importlib.util.spec_from_file_location(name, full_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load {rel_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def get_consts_module() -> Any:
    global _consts_mod
    if _consts_mod is None:
        _consts_mod = _load_module_direct("_tg_consts", os.path.join("modules", "utils", "consts.py"))
    return _consts_mod


def get_pdf_module() -> Any:
    global _pdf_mod
    if _pdf_mod is None:
        _pdf_mod = _load_module_direct("_tg_pdf", os.path.join("modules", "utils", "pdf.py"))
    return _pdf_mod


async def send_reading_pdf(
    bot: Bot,
    chat_id: int,
    *,
    user_name: str,
    birth_info: str,
    section_name: str,
    text_content: str,
    character_name: str = "Проводник",
    section_key: Optional[str] = None,
    current_date: Optional[str] = None,
    card_id: Optional[str] = None,
    card_name: Optional[str] = None,
    card_description: Optional[str] = None,
    extra_fields: Optional[dict] = None,
    caption: str = "📜 Твой персональный PDF-отчёт готов.",
) -> bool:
    """Генерирует PDF-отчёт через WeasyPrint (под семафором) и отправляет в Telegram."""
    tmp_path: Optional[str] = None
    try:
        pdf_mod = get_pdf_module()
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp_path = tmp.name

        date_str = (current_date or "").strip() or datetime.datetime.now().strftime("%d.%m.%Y")
        extra_kwargs: dict[str, Any] = {}
        if section_key:
            extra_kwargs["section_key"] = section_key
        if isinstance(extra_fields, dict):
            for k, v in extra_fields.items():
                if k not in (
                    "user_name",
                    "birth_info",
                    "section_name",
                    "text_content",
                    "output_filename",
                    "card_id",
                    "card_name",
                    "card_description",
                    "character_name",
                    "current_date",
                ):
                    extra_kwargs[k] = v

        async with _pdf_semaphore:
            await asyncio.to_thread(
                pdf_mod.generate_premium_pdf,
                user_name=user_name,
                birth_info=birth_info,
                section_name=section_name,
                text_content=text_content,
                output_filename=tmp_path,
                card_id=card_id,
                card_name=card_name,
                card_description=card_description,
                character_name=character_name,
                current_date=date_str,
                **extra_kwargs,
            )

        if not tmp_path or not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
            return False

        safe_title = "".join(c for c in section_name if c.isalnum() or c in " _-").strip() or "report"
        await bot.send_document(
            chat_id=chat_id,
            document=FSInputFile(tmp_path, filename=f"ANTI_TARO_{safe_title}.pdf"),
            caption=caption,
        )
        return True
    except Exception as e:
        logger.error(f"Ошибка генерации/отправки PDF в TG (chat_id={chat_id}): {e}")
        return False
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
