from aiogram import Router

from .card_of_day import router as card_of_day_router
from .payments import router as payments_router
from .start import router as start_router
from .tarot_spreads import router as tarot_spreads_router


def get_root_router() -> Router:
    root = Router()
    root.include_router(start_router)
    root.include_router(card_of_day_router)
    root.include_router(tarot_spreads_router)
    root.include_router(payments_router)
    return root
