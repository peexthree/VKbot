"""Админ-команды Telegram-бота (/admin, /give)."""

import os

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message
from loguru import logger

from database import add_energy_by_account, get_user_by_tg, get_user_count

router = Router(name="admin")


def _is_admin(tg_id: int) -> bool:
    raw = os.getenv("TG_ADMIN_ID") or os.getenv("ADMIN_ID") or ""
    admin_ids = {item.strip() for item in raw.split(",") if item.strip()}
    return str(tg_id) in admin_ids


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not message.from_user or not _is_admin(message.from_user.id):
        return

    total_users = await get_user_count()
    await message.answer(
        f"🛠 <b>Админ-панель Telegram-бота</b>\n\n"
        f"👥 Всего пользователей: <b>{total_users}</b>\n\n"
        f"<b>Доступные команды:</b>\n"
        f"• <code>/give &lt;tg_id&gt; &lt;amount&gt;</code> — начислить энергию пользователю"
    )


@router.message(Command("give"))
async def cmd_give(message: Message, command: CommandObject) -> None:
    if not message.from_user or not _is_admin(message.from_user.id):
        return

    parts = (command.args or "").split()
    if len(parts) != 2:
        await message.answer("Использование: <code>/give &lt;tg_id&gt; &lt;amount&gt;</code>")
        return

    try:
        target_tg_id = int(parts[0])
        amount = int(parts[1])
    except ValueError:
        await message.answer("⚠️ Ожидаются целые числа: <code>/give &lt;tg_id&gt; &lt;amount&gt;</code>")
        return

    if amount <= 0:
        await message.answer("⚠️ Количество энергии должно быть положительным числом.")
        return

    user = await get_user_by_tg(target_tg_id)
    if not user or not user.get("account_id"):
        await message.answer(f"⚠️ Пользователь с tg_id <code>{target_tg_id}</code> не найден.")
        return

    account_id = str(user["account_id"])
    if await add_energy_by_account(account_id, amount):
        logger.info(f"Admin {message.from_user.id} gave {amount} energy to tg_id={target_tg_id} (account={account_id})")
        await message.answer(
            f"✅ Пользователю <code>{target_tg_id}</code> начислено <b>+{amount} ✨</b>"
        )
    else:
        await message.answer("❌ Не удалось начислить энергию. Проверь логи.")
