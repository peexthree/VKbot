"""Точка входа Telegram-бота АНТИ-ТАР (aiogram 3 + Render Webhook / Polling)."""

import asyncio
import os
import sys

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from loguru import logger
import sentry_sdk

from ai_service import close_session
from bots.tg.handlers import get_root_router
from bots.tg.monitoring import register_error_handler, start_monitoring, stop_monitoring
from bots.tg.payments_provider import tg_lavatop_webhook, tg_yookassa_webhook
from bots.tg.scheduler import start_tg_scheduler, stop_tg_scheduler
from bots.tg.tma_api import register_tma_routes
from database import close_db, init_db

def _drop_cancelled_error(event, hint):
    """CancelledError при деплойном shutdown - не ошибка приложения (см. main.py)."""
    exc_info = (hint or {}).get("exc_info") or ()
    if len(exc_info) >= 2 and isinstance(exc_info[1], asyncio.CancelledError):
        return None
    for ex in ((event.get("exception") or {}).get("values") or []):
        if ex.get("type") == "CancelledError":
            return None
    return event


if os.getenv("SENTRY_DSN"):
    sentry_sdk.init(dsn=os.getenv("SENTRY_DSN"), traces_sample_rate=0.1, before_send=_drop_cancelled_error)


async def _healthcheck(_request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": "anti-taro-tg"})


async def _on_startup(bot: Bot) -> None:
    await init_db()
    use_webhooks = os.getenv("USE_WEBHOOKS", "false").lower() == "true"
    if use_webhooks:
        base_url = (os.getenv("WEBHOOK_BASE_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
        webhook_path = os.getenv("TG_WEBHOOK_PATH", "/tg/webhook")
        secret = os.getenv("TG_WEBHOOK_SECRET") or None
        if base_url:
            if not secret:
                logger.warning("TG_WEBHOOK_SECRET не задан — рекомендуется задать секрет вебхука!")
            await bot.set_webhook(f"{base_url}{webhook_path}", secret_token=secret, drop_pending_updates=False)
            logger.success(f"TG webhook set: {base_url}{webhook_path}")
        else:
            logger.warning("USE_WEBHOOKS=true, но WEBHOOK_BASE_URL / RENDER_EXTERNAL_URL не заданы")
    await start_monitoring(bot)
    start_tg_scheduler(bot)
    try:
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Запустить / Перезагрузить бота"),
                BotCommand(command="menu", description="Открыть главное меню"),
            ]
        )
    except Exception as e:
        logger.warning(f"Failed to set TG bot commands: {e}")
    logger.success("Telegram-бот АНТИ-ТАР запущен")


async def _on_shutdown(bot: Bot) -> None:
    stop_tg_scheduler()
    stop_monitoring()
    await close_session()
    await close_db()
    await bot.session.close()
    logger.info("Telegram-бот АНТИ-ТАР остановлен")


def main() -> None:
    token = os.getenv("TG_BOT_TOKEN", "").strip()
    if not token:
        logger.critical("Не задана переменная окружения TG_BOT_TOKEN")
        sys.exit(1)

    bot = Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(get_root_router())
    register_error_handler(dp)
    dp.startup.register(_on_startup)
    dp.shutdown.register(_on_shutdown)

    use_webhooks = os.getenv("USE_WEBHOOKS", "false").lower() == "true"
    if use_webhooks:
        # Fail-closed (аудит 2026-12): вебхук без секрета принимает поддельные
        # update от любого, кто знает URL, включая фейковый successful_payment.
        if not os.getenv("TG_WEBHOOK_SECRET"):
            logger.critical("TG_WEBHOOK_SECRET не задан при USE_WEBHOOKS=true - отказ запуска (fail-closed)")
            sys.exit(1)
        app = web.Application()
        app["tg_bot"] = bot
        app.router.add_get("/", _healthcheck)
        app.router.add_post("/tg/yookassa_webhook", tg_yookassa_webhook)
        app.router.add_post("/tg/lavatop_webhook", tg_lavatop_webhook)
        from bots.tg.ig_responder import daily_promo_story_handler
        app.router.add_get("/tg/daily_promo_story.jpg", daily_promo_story_handler)
        register_tma_routes(app)

        webhook_path = os.getenv("TG_WEBHOOK_PATH", "/tg/webhook")
        secret = os.getenv("TG_WEBHOOK_SECRET") or None
        handler = SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=secret)
        handler.register(app, path=webhook_path)
        setup_application(app, dp, bot=bot)

        port = int(os.getenv("PORT", "10000"))
        logger.info(f"Запуск TG Webhook-сервера на порту {port}")
        web.run_app(app, host="0.0.0.0", port=port)
    else:
        logger.info("Запуск TG-бота в режиме Long Polling")
        asyncio.run(dp.start_polling(bot))


if __name__ == "__main__":
    main()
