from aiogram import Router

from bots.tg.channel_gate import ChannelSubGateMiddleware, router as channel_gate_router
from bots.tg.reading_delivery import router as reading_delivery_router
from .admin import router as admin_router
from .admin_extra import router as admin_extra_router
from .admin_ig import router as admin_ig_router
from .card_of_day import router as card_of_day_router
from .mystic import router as mystic_router
from .onboarding import router as onboarding_router
from .payments import router as payments_router
from .perks import router as perks_router
from .services import router as services_router
from .settings import router as settings_router
from .skins_grimoire import router as skins_grimoire_router
from .start import router as start_router
from .support_guide import router as support_guide_router
from .tarot_spreads import router as tarot_spreads_router


def get_root_router() -> Router:
    from bots.tg.monitoring import ActivityMonitorMiddleware, BanGuardMiddleware

    root = Router()
    # Заморозка аккаунтов админом и журнал действий на outer_middleware:
    # BanGuard отрабатывает до ActivityMonitor и до фильтров роутеров.
    root.message.outer_middleware(BanGuardMiddleware())
    root.callback_query.outer_middleware(BanGuardMiddleware())
    root.message.outer_middleware(ActivityMonitorMiddleware())
    root.callback_query.outer_middleware(ActivityMonitorMiddleware())
    root.callback_query.outer_middleware(ChannelSubGateMiddleware())
    root.include_router(channel_gate_router)
    root.include_router(admin_router)
    root.include_router(admin_extra_router)
    root.include_router(admin_ig_router)
    root.include_router(start_router)
    root.include_router(onboarding_router)
    root.include_router(card_of_day_router)
    root.include_router(tarot_spreads_router)
    root.include_router(skins_grimoire_router)
    root.include_router(services_router)
    root.include_router(mystic_router)
    root.include_router(perks_router)
    root.include_router(settings_router)
    root.include_router(support_guide_router)
    root.include_router(reading_delivery_router)
    root.include_router(payments_router)
    return root
