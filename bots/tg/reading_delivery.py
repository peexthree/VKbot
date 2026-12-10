"""Единая театральная доставка разборов в Telegram:
1) Портрет ведущего персонажа
2) Текст разбора
3) Выпавшие карты (альбомом) и основа разбора
4) Кнопки: Сделать PDF-отчёт, Оставить отзыв, Поделиться, Главное меню.
"""

import asyncio
import datetime
import html
import json
import os
from typing import Optional
from urllib.parse import quote

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramRetryAfter
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto
from loguru import logger

from bots.tg.pdf_helper import get_consts_module, send_reading_pdf
from bots.tg.ui import resolve_asset_path, set_last_bot_msg_id
from cache import acquire_distributed_lock, get_tg_file_id, redis_client, release_distributed_lock, set_tg_file_id
from cards_data import get_card_data
from database import get_user_by_tg

router = Router(name="reading_delivery")


def _delivered_key(tg_id: int, section: str) -> str:
    return f"tg:delivered:{tg_id}:{section}"


async def mark_reading_delivered(tg_id: int, section: str) -> None:
    """Маркер «текст разбора уже у юзера» (спринт P1-4): хендлеры по нему
    решают, можно ли возвращать энергию при исключении после доставки.
    Ошибка Redis не пробрасывается - иначе сам рейз вызовет рефанд у коллера."""
    try:
        await redis_client.set(_delivered_key(tg_id, section), "1", ex=600)
    except Exception as e:
        logger.warning(f"mark_reading_delivered failed for tg_id={tg_id} section={section}: {e}")


async def reading_was_delivered(tg_id: int, section: str) -> bool:
    """True если в этом запуске текст уже доставлен. При недоступности Redis -
    False (fail-open в сторону юзера: рефанд как раньше)."""
    try:
        return bool(await redis_client.get(_delivered_key(tg_id, section)))
    except Exception:
        return False


async def clear_reading_delivered(tg_id: int, section: str) -> None:
    """Сброс маркера в начале платного запуска, чтобы stale-метка прошлого
    успешного разбора не подавила легитимный рефанд при сбое генерации."""
    try:
        await redis_client.delete(_delivered_key(tg_id, section))
    except Exception:
        pass


def extract_reading_text(value: object) -> str:
    """Рекурсивно извлекает читаемый текст из dict/list ответа ИИ."""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        parts = [extract_reading_text(item) for item in value]
        return "\n".join(p for p in parts if p)
    if isinstance(value, dict):
        parts = []
        for k, v in value.items():
            if k in ("star_code", "error", "status"):
                continue
            extracted = extract_reading_text(v)
            if extracted:
                parts.append(extracted)
        return "\n\n".join(parts)
    return ""


def format_ai_reading(result: object) -> str:
    """Нормализует ответ generate_section (dict/list/str) в читаемый текст или '' при ошибке."""
    if isinstance(result, dict):
        if result.get("text") in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            return ""
        return extract_reading_text(result).strip()
    if isinstance(result, list):
        return extract_reading_text(result).strip()
    if isinstance(result, str):
        cleaned = result.strip()
        if cleaned in ("ERROR_RPM_LIMIT", "ERROR_AI_UNAVAILABLE"):
            return ""
        return cleaned
    return ""


def _skin_info(skin_key: str) -> tuple[str, Optional[str]]:
    """Возвращает (отображаемое имя персонажа, путь к портрету)."""
    try:
        consts = get_consts_module()
        name = consts.SKIN_DISPLAY_NAMES.get(skin_key, skin_key)
        rel = consts.SKIN_VISUALS.get(skin_key)
        return name, resolve_asset_path(rel)
    except Exception:
        return skin_key, None


def reading_actions_kb(*, section: str, tg_id: int, include_pdf: bool = True) -> InlineKeyboardMarkup:
    """Кнопки продолжения после любого разбора."""
    bot_username = os.getenv("TG_BOT_USERNAME", "").strip().lstrip("@")
    share_link = f"https://t.me/{bot_username}?start=ref_{tg_id}" if bot_username else "https://t.me/"
    share_text = "Смотри, какой точный разбор я получил(а) в АНТИ-ТАР 🔮"
    share_url = f"https://t.me/share/url?url={quote(share_link)}&text={quote(share_text)}"

    rows = []
    if include_pdf:
        rows.append([InlineKeyboardButton(text="📜 Сделать PDF-отчёт", callback_data="tg:make_pdf")])
    rows.append(
        [
            InlineKeyboardButton(text="⭐ Оставить отзыв", callback_data=f"tg:feedback:{section}"),
            InlineKeyboardButton(text="🔗 Поделиться", url=share_url),
        ]
    )
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _send_cached_photo(bot: Bot, chat_id: int, photo_path: str, caption: str) -> None:
    asset_key = os.path.normpath(photo_path).replace("\\", "/")
    cached_fid = await get_tg_file_id(asset_key)
    photo_input = cached_fid if cached_fid else FSInputFile(photo_path)
    sent = await bot.send_photo(chat_id=chat_id, photo=photo_input, caption=caption[:1000])
    if sent.photo and not cached_fid:
        await set_tg_file_id(asset_key, sent.photo[-1].file_id)


async def _save_last_reading_for_pdf(tg_id: int, payload: dict) -> None:
    try:
        await redis_client.set(
            f"tg:last_reading:{tg_id}",
            json.dumps(payload, ensure_ascii=False),
            ex=86400,
        )
    except Exception as e:
        logger.debug(f"Redis save last_reading error ({tg_id}): {e}")


def _split_plain_chunks(text: str, max_chars: int = 3300) -> list[str]:
    """Разбивает raw-текст на куски до max_chars по границам абзацев/пробелов до html.escape."""
    cleaned = text.strip()
    if not cleaned:
        return [""]
    chunks: list[str] = []
    remaining = cleaned
    while len(remaining) > max_chars:
        split_at = remaining.rfind("\n", 0, max_chars)
        if split_at < max_chars // 2:
            split_at = remaining.rfind(" ", 0, max_chars)
        if split_at < max_chars // 2:
            split_at = max_chars
        chunks.append(remaining[:split_at].rstrip())
        remaining = remaining[split_at:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


async def _send_message_safe(bot: Bot, chat_id: int, text: str, **kwargs):
    try:
        return await bot.send_message(chat_id=chat_id, text=text, **kwargs)
    except TelegramRetryAfter as e:
        await asyncio.sleep(min(float(e.retry_after) + 0.2, 5.0))
        return await bot.send_message(chat_id=chat_id, text=text, **kwargs)


async def deliver_reading(
    bot: Bot,
    chat_id: int,
    tg_id: int,
    *,
    section: str,
    title: str,
    reading_text: str,
    skin_key: str,
    user_name: str,
    birth_info: str,
    basis_lines: list[str],
    card_ids: Optional[list[str]] = None,
    card_names: Optional[list[str]] = None,
    raw_data: Optional[dict] = None,
    footer_note: str = "",
    include_pdf_button: bool = True,
) -> None:
    """Единая последовательность выдачи разбора:
    1) Картинка персонажа-ведущего
    2) Текст разбора
    3) Выпавшие карты (если есть) + на чём основывался разбор
    4) Кнопки: PDF-отчёт, Отзыв, Поделиться, Главное меню.
    """
    skin_name, skin_photo = _skin_info(skin_key)
    safe_title = html.escape(title)
    safe_skin = html.escape(skin_name)

    # 1. Портрет персонажа, который вещает
    if skin_photo:
        try:
            await _send_cached_photo(
                bot,
                chat_id,
                skin_photo,
                f"🔮 <b>{safe_skin}</b>\n<i>{safe_title}</i>",
            )
        except Exception as e:
            logger.warning(f"Не удалось отправить портрет персонажа {skin_key}: {e}")

    # 2. Текст разбора (разбиваем ДО html.escape, чтобы не резать HTML-сущности)
    header = f"<b>{safe_title}</b>\n\n" if not skin_photo else ""
    raw_chunks = _split_plain_chunks(reading_text, max_chars=3300)
    for idx, raw_chunk in enumerate(raw_chunks):
        escaped_chunk = html.escape(raw_chunk)
        msg_text = f"{header}{escaped_chunk}" if idx == 0 else escaped_chunk
        await _send_message_safe(bot, chat_id, msg_text)

    # Текст разбора у юзера - с этого момента рефанд запрещён (P1-4),
    # даже если упадут карты или финальные кнопки ниже
    await mark_reading_delivered(tg_id, section)

    # 3. Картинки выпавших карт (если есть)
    if card_ids:
        media_items = []
        media_keys = []
        for idx, cid in enumerate(card_ids[:10]):
            card_img_path = resolve_asset_path(f"{cid}.jpeg")
            if not card_img_path:
                continue
            asset_key = card_img_path.replace("\\", "/")
            cached_fid = await get_tg_file_id(asset_key)
            media_obj = cached_fid if cached_fid else FSInputFile(card_img_path)
            cname = html.escape(str(card_names[idx] if card_names and idx < len(card_names) else f"Аркан #{cid}"))
            cap = f"🃏 {idx + 1}. {cname}"
            media_items.append(InputMediaPhoto(media=media_obj, caption=cap[:1000]))
            media_keys.append((asset_key, cached_fid))

        if media_items:
            try:
                sent_msgs = await bot.send_media_group(chat_id=chat_id, media=media_items)
                for idx, sent_m in enumerate(sent_msgs):
                    if sent_m.photo and idx < len(media_keys) and not media_keys[idx][1]:
                        await set_tg_file_id(media_keys[idx][0], sent_m.photo[-1].file_id)
            except Exception as me:
                logger.warning(f"Не удалось отправить альбом карт: {me}")

    # Сохраняем контекст разбора для кнопки «Сделать PDF-отчёт»
    first_cid = str(card_ids[0]) if card_ids else None
    first_cname = card_names[0] if card_names else None
    first_cdesc = ""
    if first_cid:
        cdata = get_card_data(first_cid)
        first_cname = first_cname or cdata.get("name") or ""
        first_cdesc = cdata.get("meaning") or cdata.get("description") or ""

    extra_fields: dict = {}
    if isinstance(raw_data, dict):
        for rk, rv in raw_data.items():
            if rk in (
                "tarot_arcana_analysis",
                "karmic_lesson",
                "energy_alignment_tips",
                "daily_affirmations",
                "geom_analysis",
                "activation_ritual",
                "energy_vector",
                "focus_mantras",
                "iris_or_line_decoding",
                "spiritual_vulnerability",
                "intuition_unlk",
                "daily_mudras",
                "message_from_abyss",
                "shadow_integration",
                "sacred_taboo",
                "astral_totem_ritual",
                "macrocosm_resonance",
                "balance_formula",
                "space_alignment",
                "cosmic_frequency_status",
                "shadow_side",
                "affirmations",
                "thirty_day_forecast",
                "activation_recommendations",
                "interesting_facts",
                "activation_level",
                "activation_comment",
            ) and rv:
                extra_fields[rk] = rv
    if card_ids and len(card_ids) > 1:
        extra_fields["cards"] = [str(c) for c in card_ids]

    await _save_last_reading_for_pdf(
        tg_id,
        {
            "user_name": user_name,
            "birth_info": birth_info,
            "section_key": section,
            "section_name": title,
            "text_content": reading_text.strip(),
            "character_name": skin_name,
            "current_date": datetime.datetime.now().strftime("%d.%m.%Y"),
            "card_id": first_cid,
            "card_name": first_cname,
            "card_description": first_cdesc,
            "extra_fields": extra_fields,
        },
    )

    # 4. На чём основывался разбор + кнопки продолжения
    basis_block = "\n".join(f"• {html.escape(line)}" for line in basis_lines if line)
    summary_parts = [f"🧭 <b>Основа разбора:</b>\n{basis_block}" if basis_block else "🧭 <b>Разбор завершён</b>"]
    if footer_note:
        summary_parts.append(footer_note)

    last_sent = await _send_message_safe(
        bot,
        chat_id,
        "\n\n".join(summary_parts),
        reply_markup=reading_actions_kb(
            section=section,
            tg_id=tg_id,
            include_pdf=include_pdf_button,
        ),
    )
    if last_sent:
        await set_last_bot_msg_id(chat_id, last_sent.message_id)


@router.callback_query(F.data == "tg:make_pdf")
async def cb_make_pdf(callback: CallbackQuery) -> None:
    if not callback.from_user or not callback.message or not callback.bot:
        await callback.answer()
        return

    tg_id = callback.from_user.id
    lock_key = f"pdf:{tg_id}"
    if not await acquire_distributed_lock(lock_key, ttl=30):
        await callback.answer("⏳ PDF уже собирается, подожди несколько секунд.")
        return

    try:
        try:
            raw = await redis_client.get(f"tg:last_reading:{tg_id}")
            if isinstance(raw, bytes):
                raw = raw.decode("utf-8")
            data = json.loads(raw) if raw else None
        except Exception:
            data = None

        if not data:
            await callback.answer("Данные последнего разбора устарели. Запусти новый разбор ✨", show_alert=True)
            return

        await callback.answer("Собираю твой премиум PDF-отчёт 📜")

        # Дополняем метаданные карты, только если карта реально участвовала в разборе
        # (не подставляем чужую Карту Судьбы, чтобы картинка не противоречила тексту ИИ)
        if data.get("card_id"):
            cdata = get_card_data(str(data["card_id"]))
            if not data.get("card_name"):
                data["card_name"] = cdata.get("name") or ""
            if not data.get("card_description"):
                data["card_description"] = cdata.get("meaning") or cdata.get("description") or ""

        ok = await send_reading_pdf(
            callback.bot,
            callback.message.chat.id,
            user_name=data.get("user_name") or "Путник",
            birth_info=data.get("birth_info") or "—",
            section_name=data.get("section_name") or "Разбор",
            section_key=data.get("section_key"),
            text_content=data.get("text_content") or "",
            character_name=data.get("character_name") or "Проводник",
            current_date=data.get("current_date") or datetime.datetime.now().strftime("%d.%m.%Y"),
            card_id=data.get("card_id"),
            card_name=data.get("card_name"),
            card_description=data.get("card_description"),
            extra_fields=data.get("extra_fields") if isinstance(data.get("extra_fields"), dict) else None,
        )
        if not ok:
            await callback.bot.send_message(
                chat_id=callback.message.chat.id,
                text="⚠️ Не удалось сформировать PDF прямо сейчас. Попробуй чуть позже.",
            )
    finally:
        await release_distributed_lock(lock_key)
