"""Хендлеры поддержки, отзывов и гида по АНТИ-ТАР для Telegram-бота."""

import html
import json
import os
from typing import Optional

from aiogram import F, Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from loguru import logger

from bots.tg.keyboards import back_to_menu_kb
from bots.tg.ui import ghost_edit, resolve_asset_path
from cache import get_fsm_state, platform_key, set_fsm_state
from database import get_user_by_tg, save_feedback

router = Router(name="support_guide")

_FSM_STEP_SUPPORT = "tg_waiting_support_question"
_FSM_STEP_FEEDBACK = "tg_waiting_feedback_comment"

_GUIDE_TOPICS: dict[str, tuple[str, str]] = {
    "energy": (
        "⚡ Как работает Энергия",
        "⚡ <b>Как работает Энергия</b>\n\n"
        "Энергия — это внутренняя валюта АНТИ-ТАР для глубоких разборов, раскладов и артефактов.\n\n"
        "• <b>Карта дня</b> — доступна бесплатно раз в сутки.\n"
        "• <b>Расклады и услуги</b> — расходуют энергию в зависимости от глубины анализа.\n"
        "• <b>Пополнение</b> — доступно в разделе «💎 Пополнить энергию», а также через бонусы, "
        "промокоды из нашего Telegram-канала (@antitar_channel) и приглашения друзей в «👥 Мой круг».",
    ),
    "services": (
        "🔮 Услуги и PDF",
        "🔮 <b>Услуги и PDF</b>\n\n"
        "В разделе «🌌 Услуги и PDF» собраны персональные астрологические, нумерологические и "
        "таро-инструменты.\n\n"
        "• После завершения глубокого разбора бот формирует структурированный результат и, "
        "при наличии формата, готовый <b>PDF-артефакт</b>.\n"
        "• Для точных натальных расчётов укажи дату, время и город рождения в «⚙️ Настройки».",
    ),
    "syndicate": (
        "👥 Мой круг и Ранги",
        "👥 <b>Мой круг и Ранги</b>\n\n"
        "Приглашай друзей по своей персональной ссылке из раздела «👥 Мой круг».\n\n"
        "• За каждого приглашённого участника ты получаешь бонусную энергию и прогресс ранга.\n"
        "• Чем выше твой ранг в круге, тем больше дополнительных привилегий и наград открывается.\n"
        "• Ежедневные прогнозы и промокоды ищи в нашем Telegram-канале: @antitar_channel.",
    ),
    "grimoire": (
        "📖 Мои расклады и Уровни",
        "📖 <b>Мои расклады и Уровни</b>\n\n"
        "Раздел «Мои расклады» — это твоя личная книга пути и накопленной мудрости в АНТИ-ТАР.\n\n"
        "• Каждый ритуал, карта дня и разбор повышают твой опыт и уровень.\n"
        "• В «🎭 Наставники» ты можешь выбрать проводника (скин), который меняет стиль "
        "общения и атмосферу ответов.",
    ),
}

_SECTION_LABELS: dict[str, str] = {
    "tarot": "Расклады Таро",
    "card_of_day": "Карта дня",
    "services": "Услуги и PDF",
    "mystic": "По фото, ладони и снам",
    "support": "Поддержка",
    "general": "Общий отзыв",
}


class _SupportGuideFsmFilter(BaseFilter):
    """Фильтр Redis FSM для текстовых шагов поддержки и отзывов."""

    def __init__(self, step: str) -> None:
        self.step = step

    async def __call__(self, message: Message) -> bool:
        if not message.from_user or not message.text or message.text.startswith("/"):
            return False
        raw = await get_fsm_state(platform_key("tg", message.from_user.id))
        if not raw:
            return False
        try:
            state = json.loads(raw)
            return isinstance(state, dict) and state.get("step") == self.step
        except Exception:
            return raw == self.step


async def _get_fsm_payload(tg_id: int) -> dict:
    raw = await get_fsm_state(platform_key("tg", tg_id))
    if not raw:
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


async def _clear_fsm_if_ours(tg_id: int) -> None:
    payload = await _get_fsm_payload(tg_id)
    if payload.get("step") in {_FSM_STEP_SUPPORT, _FSM_STEP_FEEDBACK}:
        await set_fsm_state(platform_key("tg", tg_id), "")


def _get_admin_ids() -> list[int]:
    raw = os.getenv("TG_ADMIN_ID") or os.getenv("ADMIN_ID") or ""
    result: list[int] = []
    for item in raw.split(","):
        cleaned = item.strip()
        if cleaned.lstrip("-").isdigit():
            result.append(int(cleaned))
    return result


def _feedback_stars_kb(section: str) -> InlineKeyboardMarkup:
    stars_row = [
        InlineKeyboardButton(
            text=f"⭐ {n}",
            callback_data=f"tg:rate:{section}:{n}",
        )
        for n in range(1, 6)
    ]
    return InlineKeyboardMarkup(
        inline_keyboard=[
            stars_row,
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _feedback_skip_kb(section: str, rating: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пропустить",
                    callback_data=f"tg:rate_skip:{section}:{rating}",
                )
            ],
            [InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")],
        ]
    )


def _guide_menu_kb(active_topic: Optional[str] = None) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for topic_key, (label, _) in _GUIDE_TOPICS.items():
        prefix = "• " if topic_key == active_topic else ""
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{prefix}{label}",
                    callback_data=f"tg:guide:{topic_key}",
                )
            ]
        )
    if active_topic is not None:
        rows.append([InlineKeyboardButton(text="⬅️ Назад к гиду", callback_data="tg:guide")])
    rows.append([InlineKeyboardButton(text="⬅️ В главное меню", callback_data="tg:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def _finalize_feedback(
    bot,
    chat_id: int,
    tg_id: int,
    section: str,
    rating: int,
    comment: Optional[str],
    *,
    message_id: Optional[int] = None,
) -> None:
    await set_fsm_state(platform_key("tg", tg_id), "")
    user = await get_user_by_tg(tg_id) or {}
    target_user_id = user.get("vk_id") or tg_id

    try:
        await save_feedback(target_user_id, section, rating, comment)
    except Exception as e:
        logger.error(f"TG save_feedback failed (tg_id={tg_id}, section={section}): {e}")

    stars = "⭐" * max(1, min(5, rating))
    await ghost_edit(
        bot,
        chat_id,
        f"🙏 <b>Благодарю за отзыв!</b>\n\n"
        f"Твоя оценка: {stars} ({rating}/5)\n"
        f"Это помогает пространству АНТИ-ТАР становиться точнее и глубже.",
        reply_markup=back_to_menu_kb(),
        message_id=message_id,
    )


# ---------------------------------------------------------------------------
# Поддержка (tg:support)
# ---------------------------------------------------------------------------


@router.callback_query(F.data == "tg:support")
async def cb_support(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    tg_id = callback.from_user.id
    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps({"step": _FSM_STEP_SUPPORT}, ensure_ascii=False),
    )

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🕯 <b>Служба поддержки АНТИ-ТАР</b>\n\n"
        "Опиши свой вопрос, проблему или пожелание одним сообщением — "
        "я передам его напрямую хранителю.\n\n"
        "<i>Напиши сообщение в чат или вернись в меню.</i>",
        reply_markup=back_to_menu_kb(),
        photo_path=resolve_asset_path("uslugi/settings.jpeg"),
        message_id=callback.message.message_id,
    )


@router.message(_SupportGuideFsmFilter(_FSM_STEP_SUPPORT))
async def msg_support_question(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    tg_id = message.from_user.id
    question_text = message.text.strip()
    await set_fsm_state(platform_key("tg", tg_id), "")

    if not question_text:
        await ghost_edit(
            message.bot,
            message.chat.id,
            "Пожалуйста, напиши текст вопроса, чтобы я мог передать его в поддержку.",
            reply_markup=back_to_menu_kb(),
        )
        return

    admin_ids = _get_admin_ids()
    if not admin_ids:
        logger.warning(f"TG support question from {tg_id}, but TG_ADMIN_ID/ADMIN_ID is not set")
    else:
        full_name = html.escape(message.from_user.full_name or "Пользователь")
        username = f" (@{html.escape(message.from_user.username)})" if message.from_user.username else ""
        admin_text = (
            f"📩 <b>Новый вопрос в поддержку (TG)</b>\n\n"
            f"От: <b>{full_name}</b>{username}\n"
            f"TG ID: <code>{tg_id}</code>\n\n"
            f"💬 {html.escape(question_text)}"
        )
        admin_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="✍️ Ответить пользователю",
                        callback_data=f"tg_adm:reply:{tg_id}",
                    )
                ]
            ]
        )
        for admin_id in admin_ids:
            try:
                await message.bot.send_message(
                    admin_id,
                    admin_text,
                    reply_markup=admin_kb,
                )
            except Exception as e:
                logger.error(f"Failed to forward TG support question to admin {admin_id}: {e}")

    await ghost_edit(
        message.bot,
        message.chat.id,
        "✨ <b>Вопрос отправлен хранителю!</b>\n\n"
        "Ответ придёт прямо в этот чат, как только администратор его рассмотрит.",
        reply_markup=back_to_menu_kb(),
    )


# ---------------------------------------------------------------------------
# Отзывы (tg:feedback:<section>, tg:rate:<section>:<rating>, tg:rate_skip:...)
# ---------------------------------------------------------------------------


@router.callback_query(F.data.startswith("tg:feedback:"))
async def cb_feedback(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return

    await _clear_fsm_if_ours(callback.from_user.id)
    section = callback.data.split(":", 2)[2].strip() or "general"
    section_title = html.escape(_SECTION_LABELS.get(section, section))

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"🌟 <b>Оценка раздела: {section_title}</b>\n\n"
        f"Выбери количество звёзд от 1 до 5:",
        reply_markup=_feedback_stars_kb(section),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:rate:"))
async def cb_rate(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return

    parts = callback.data.split(":")
    if len(parts) < 4:
        return

    section = parts[2].strip() or "general"
    try:
        rating = int(parts[3])
    except ValueError:
        return
    rating = max(1, min(5, rating))

    tg_id = callback.from_user.id
    await set_fsm_state(
        platform_key("tg", tg_id),
        json.dumps(
            {
                "step": _FSM_STEP_FEEDBACK,
                "section": section,
                "rating": rating,
            },
            ensure_ascii=False,
        ),
    )

    stars = "⭐" * rating
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        f"Ты выбрал: {stars} ({rating}/5)\n\n"
        f"Если хочешь, напиши короткий комментарий к отзыву в ответном сообщении "
        f"или нажми «Пропустить».",
        reply_markup=_feedback_skip_kb(section, rating),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:rate_skip:"))
async def cb_rate_skip(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return

    parts = callback.data.split(":")
    if len(parts) < 4:
        return

    section = parts[2].strip() or "general"
    try:
        rating = int(parts[3])
    except ValueError:
        return
    rating = max(1, min(5, rating))

    await _finalize_feedback(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        section,
        rating,
        None,
        message_id=callback.message.message_id,
    )


@router.message(_SupportGuideFsmFilter(_FSM_STEP_FEEDBACK))
async def msg_feedback_comment(message: Message) -> None:
    if not message.from_user or not message.bot or not message.text:
        return

    tg_id = message.from_user.id
    payload = await _get_fsm_payload(tg_id)
    section = str(payload.get("section") or "general")
    try:
        rating = int(payload.get("rating") or 5)
    except (TypeError, ValueError):
        rating = 5
    rating = max(1, min(5, rating))
    comment = message.text.strip() or None

    await _finalize_feedback(
        message.bot,
        message.chat.id,
        tg_id,
        section,
        rating,
        comment,
    )


# ---------------------------------------------------------------------------
# Гид по АНТИ-ТАР (tg:guide, tg:guide:<topic>)
# ---------------------------------------------------------------------------


@router.callback_query(F.data == "tg:guide")
async def cb_guide(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot:
        return

    await _clear_fsm_if_ours(callback.from_user.id)

    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        "🧭 <b>Гид по АНТИ-ТАР</b>\n\n"
        "Добро пожаловать в путеводитель по системе.\n"
        "Выбери интересующий раздел ниже, чтобы узнать детали:",
        reply_markup=_guide_menu_kb(),
        photo_path=resolve_asset_path("uslugi/guide.jpeg"),
        message_id=callback.message.message_id,
    )


@router.callback_query(F.data.startswith("tg:guide:"))
async def cb_guide_topic(callback: CallbackQuery) -> None:
    await callback.answer()
    if not callback.from_user or not callback.message or not callback.bot or not callback.data:
        return

    await _clear_fsm_if_ours(callback.from_user.id)
    topic = callback.data.split(":", 2)[2].strip()

    topic_entry = _GUIDE_TOPICS.get(topic)
    if not topic_entry:
        await ghost_edit(
            callback.bot,
            callback.message.chat.id,
            "🧭 <b>Гид по АНТИ-ТАР</b>\n\nРаздел не найден. Выбери тему из списка:",
            reply_markup=_guide_menu_kb(),
            photo_path=resolve_asset_path("uslugi/guide.jpeg"),
            message_id=callback.message.message_id,
        )
        return

    _, text = topic_entry
    await ghost_edit(
        callback.bot,
        callback.message.chat.id,
        text,
        reply_markup=_guide_menu_kb(active_topic=topic),
        photo_path=resolve_asset_path("uslugi/guide.jpeg"),
        message_id=callback.message.message_id,
    )
