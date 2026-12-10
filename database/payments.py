import datetime
from loguru import logger
from database.config import URL, KEY, HEADERS
import database.core as core

async def is_payment_processed(payment_id: str) -> bool:
    """Проверяет, был ли платеж уже обработан (защита от дублей)"""
    if not URL or not KEY or core.session is None: return False
    try:
        async with core.session.get(
            f"{URL}/rest/v1/processed_payments",
            headers=HEADERS,
            params={"payment_id": f"eq.{payment_id}"},
        ) as r:
            if r.status == 200:
                data = await r.json()
                return len(data) > 0
    except Exception as e:
        logger.error(f"Error checking payment {payment_id}: {e}")
    return False

async def mark_payment_as_processed(payment_id: str):
    """Помечает платеж как обработанный"""
    if not URL or not KEY or core.session is None: return False
    payload = {
        "payment_id": payment_id,
        "processed_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }
    try:
        async with core.session.post(f"{URL}/rest/v1/processed_payments", headers=HEADERS, json=payload) as r:
            return r.status in (200, 201, 204)
    except Exception as e:
        logger.error(f"Error marking payment {payment_id} as processed: {e}")
        return False

async def unmark_payment_as_processed(payment_id: str):
    """Снимает claim платежа (откат claim-first цепочки при сбое зачисления,
    чтобы ретрай провайдера мог повторить начисление). Фильтр - параметром."""
    if not URL or not KEY or core.session is None: return False
    try:
        async with core.session.delete(
            f"{URL}/rest/v1/processed_payments",
            headers=HEADERS,
            params={"payment_id": f"eq.{payment_id}"},
        ) as r:
            return r.status in (200, 204)
    except Exception as e:
        logger.error(f"Error unmarking payment {payment_id}: {e}")
        return False

async def credit_payment_atomic(payment_id: str, account_id: str, energy: int) -> str:
    """Атомарно: пометить платёж + начислить энергию одной транзакцией в БД.

    Возвращает "credited" / "already_processed" / "failed".
    Одна RPC вместо пары add_energy + mark_payment_as_processed: падение
    между начислением и меткой больше не даёт дубля при ретрае провайдера.
    Если RPC ещё не применена в Supabase (нет функции) - вернёт "failed",
    вызывающий код уходит в легаси-путь с is_processed+mark."""
    if not URL or not KEY or core.session is None: return "failed"
    result = await core.call_rpc("credit_payment_atomic", {
        "p_payment_id": str(payment_id),
        "p_account_id": str(account_id),
        "p_amount": int(energy),
    })
    rows = result if isinstance(result, list) else ([result] if isinstance(result, dict) else [])
    for row in rows:
        if not isinstance(row, dict):
            continue
        if row.get("already_processed"):
            return "already_processed"
        if row.get("success"):
            try:
                core._invalidate_user_caches(account_id=str(account_id))
            except Exception:
                pass
            return "credited"
    return "failed"
