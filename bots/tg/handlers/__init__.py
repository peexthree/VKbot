from aiogram import Router

from .card_of_day import router as card_of_day_router
from .start import router as start_router


def get_root_router() -> Router:
    root = Router()
    root.include_router(start_router)
    root.include_router(card_of_day_router)
    return root
