"""Фоновый автоответчик на комментарии Instagram (@antitar.ru) без расхода лимитов Gemini."""

import os
import random
from typing import Optional

import aiohttp
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from cache import redis_client

GRAPH_BASE = "https://graph.facebook.com/v22.0"

TRIGGER_WORDS = (
    "сумк", "котом", "узел", "рога", "ладон",
    "разбор", "бот", "хочу", "ссылк", "таро", "аркан", "плюс", "+",
)

_FLUFFY_REPLIES = {
    "bag": [
        "Хе-хе, вот и я говорю — реальность подменили! 😈 Забирай бесплатный разбор своего Аркана по ссылке в шапке профиля ✨",
        "О да, Сумка — это знак, что у тебя уже есть скрытый опыт! 🃏 Жми на ссылку в профиле — посмотрим твой Аркан 🔮",
    ],
    "bindle": [
        "Хе-хе, поздравляю — ты из старой ветки реальности! 🌀 Загляни в бота по ссылке в профиле, узнай свой главный Аркан ✨",
        "Классический узелок! 😈 Но реальность сдвинулась — проверь свой расклад за 15 сек по ссылке в шапке 🔮",
    ],
    "default": [
        "Хе-хе, чувствую запах удачи! ✨ Забери 50 энергии и личный разбор от меня по ссылке в шапке профиля 🔮",
        "Не просто так этот ролик тебе попался 😈 Забирай бесплатную Карту Дня в боте — ссылка в профиле! ✨",
    ],
}

_RASPUTIN_REPLIES = {
    "horns": [
        "Сильная память — ветка реальности сдвинулась. Загляни в бота по ссылке в профиле, раскроем твой Аркан 🔥",
        "Многие помнят именно этот знак. Воля сильнее обстоятельств — забери личный разбор по ссылке в шапке 🔮",
    ],
    "palm": [
        "Именно так — открытая ладонь, ключ уже у тебя! 🔥 Забери разбор своей силы в боте по ссылке в профиле ✨",
        "Верно видишь знак. Пора разбудить внутренний огонь — ссылка на твой разбор в шапке профиля 🔮",
    ],
    "default": [
        "Случайностей нет — раз ты здесь, Аркан уже зовёт. Забери свой разбор в боте по ссылке в шапке 🔥",
        "Внутренний огонь не обманет. Забирай 50 энергии на личный расклад по ссылке в профиле 🔮",
    ],
}

_DM_TEXT = (
    "✨ Привет! Вот твой портал в АНТИ-ТАР — забирай 50 ✨ энергии и личный разбор Аркана:\n"
    "• Telegram: https://t.me/ANTITAR_BOT\n"
    "• VK: https://vk.ru/im/convo/-219181948\n"
    "• Сайт: https://antitar.ru"
)


def _pick_reply(post_caption: str, comment_text: str) -> str:
    cap = (post_caption or "").lower()
    txt = (comment_text or "").lower()

    if "дьявол" in cap or "распутин" in cap or "ладон" in cap:
        if "рог" in txt:
            return random.choice(_RASPUTIN_REPLIES["horns"])
        if "ладон" in txt or "ключ" in txt:
            return random.choice(_RASPUTIN_REPLIES["palm"])
        return random.choice(_RASPUTIN_REPLIES["default"])

    if "сумк" in txt:
        return random.choice(_FLUFFY_REPLIES["bag"])
    if "котом" in txt or "узел" in txt:
        return random.choice(_FLUFFY_REPLIES["bindle"])
    return random.choice(_FLUFFY_REPLIES["default"])


async def _send_private_dm(
    session: aiohttp.ClientSession,
    ig_user_id: str,
    token: str,
    comment_id: str,
) -> None:
    url = f"{GRAPH_BASE}/{ig_user_id}/messages"
    payload = {"recipient": {"comment_id": comment_id}, "message": {"text": _DM_TEXT}}
    try:
        async with session.post(url, params={"access_token": token}, json=payload) as resp:
            if resp.status >= 400:
                body = await resp.text()
                logger.debug(f"IG DM skipped ({resp.status}) for {comment_id}: {body[:160]}")
    except Exception as e:
        logger.debug(f"IG DM error for {comment_id}: {e}")


async def poll_instagram_comments() -> None:
    """Проверяет новые комментарии под Reels @antitar.ru и отвечает шаблонно без вызова Gemini."""
    token = os.getenv("IG_ACCESS_TOKEN", "").strip()
    ig_user_id = os.getenv("IG_USER_ID", "").strip()
    if not token or not ig_user_id:
        return

    timeout = aiohttp.ClientTimeout(total=20)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        try:
            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}",
                params={"fields": "username", "access_token": token},
            ) as r:
                if r.status != 200:
                    logger.warning(f"IG responder profile check failed: {r.status}")
                    return
                my_username = ((await r.json()).get("username") or "antitar.ru").lower()

            async with session.get(
                f"{GRAPH_BASE}/{ig_user_id}/media",
                params={"fields": "id,caption,comments_count", "limit": 8, "access_token": token},
            ) as r:
                if r.status != 200:
                    return
                media_items = (await r.json()).get("data", [])

            replied_now = 0
            for m in media_items:
                if int(m.get("comments_count") or 0) == 0:
                    continue
                async with session.get(
                    f"{GRAPH_BASE}/{m['id']}/comments",
                    params={"fields": "id,username,text", "access_token": token},
                ) as cr:
                    if cr.status != 200:
                        continue
                    comments = (await cr.json()).get("data", [])

                for c in comments:
                    cid = str(c.get("id") or "")
                    uname = (c.get("username") or "").lower()
                    text = (c.get("text") or "").strip()
                    if not cid or not text or uname == my_username:
                        continue

                    redis_key = f"ig:replied:{cid}"
                    try:
                        acquired = await redis_client.set(redis_key, "1", ex=86400 * 60, nx=True)
                        if not acquired:
                            continue
                    except Exception as e:
                        logger.debug(f"IG responder redis error: {e}")
                        continue

                    reply_text = _pick_reply(m.get("caption") or "", text)
                    async with session.post(
                        f"{GRAPH_BASE}/{cid}/replies",
                        data={"message": reply_text, "access_token": token},
                    ) as rr:
                        if rr.status < 400:
                            replied_now += 1
                            if any(t in text.lower() for t in TRIGGER_WORDS):
                                await _send_private_dm(session, ig_user_id, token, cid)
                        else:
                            err_body = await rr.text()
                            logger.warning(f"IG reply failed ({rr.status}) for {cid}: {err_body[:160]}")

            if replied_now:
                logger.info(f"IG responder: replied to {replied_now} new comment(s)")
        except Exception as e:
            logger.warning(f"IG responder poll error: {e}")


def register_ig_responder_job(scheduler: AsyncIOScheduler) -> Optional[object]:
    """Регистрирует 5-минутный крон автоответчика Instagram в планировщике бота."""
    if not os.getenv("IG_ACCESS_TOKEN") or not os.getenv("IG_USER_ID"):
        logger.info("IG responder skipped: IG_ACCESS_TOKEN or IG_USER_ID not set")
        return None
    return scheduler.add_job(
        poll_instagram_comments,
        trigger=IntervalTrigger(minutes=5),
        id="tg_ig_comment_responder",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
