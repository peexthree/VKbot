"""Платёжные провайдеры для Telegram-бота: ЮKassa и Lava.top."""

import hmac
import html
import ipaddress
import os
import uuid
from typing import Optional

from aiohttp import BasicAuth, ClientSession, web
from aiogram import Bot
from loguru import logger

from database import (
    add_energy_by_account,
    add_event,
    credit_payment_atomic,
    get_user_by_account_id,
    is_payment_processed,
    mark_payment_as_processed,
)

_YOOKASSA_TRUSTED_NETWORKS = (
    ipaddress.ip_network("185.71.76.0/27"),
    ipaddress.ip_network("185.71.77.0/27"),
    ipaddress.ip_network("77.75.153.0/25"),
    ipaddress.ip_network("77.75.154.128/25"),
    ipaddress.ip_network("2a02:5180::/32"),
)
_YOOKASSA_TRUSTED_IPS = (
    ipaddress.ip_address("77.75.156.11"),
    ipaddress.ip_address("77.75.156.35"),
)


def verify_yookassa_ip(ip_str: str) -> bool:
    """Проверяет, что вебхук пришёл от официальных IP-адресов ЮKassa."""
    try:
        client_ip = ipaddress.ip_address(ip_str.strip())
        if client_ip in _YOOKASSA_TRUSTED_IPS:
            return True
        return any(client_ip in net for net in _YOOKASSA_TRUSTED_NETWORKS)
    except Exception:
        return False


async def verify_yookassa_payment(payment_id: str) -> Optional[dict]:
    """Серверная верификация платежа через API ЮKassa."""
    shop_id = os.getenv("YOOKASSA_SHOP_ID", "").strip()
    secret_key = os.getenv("YOOKASSA_SECRET_KEY", "").strip()
    if not shop_id or not secret_key:
        logger.error("YOOKASSA_SHOP_ID/YOOKASSA_SECRET_KEY не настроены")
        return None
    try:
        async with ClientSession() as session:
            async with session.get(
                f"https://api.yookassa.ru/v3/payments/{payment_id}",
                auth=BasicAuth(shop_id, secret_key),
                timeout=15,
            ) as resp:
                if resp.status == 200:
                    return await resp.json()
                text = await resp.text()
                logger.error(f"Yookassa verification error for {payment_id}: {resp.status} - {text}")
    except Exception as e:
        logger.error(f"Exception during Yookassa verification: {e}")
    return None

# Единый прайс платформы (спринт 2026-12): рубли выровнены с VK-эталоном
# (5000 энергии = 500 ₽, 10000 = 1000 ₽). Ключ "all" переименован в
# "topup_3000", чтобы не пересекался с VK-услугой полной натальной карты.
ENERGY_TARIFFS: dict[str, dict] = {
    "topup_tripwire": {"label": "⚡ 1 200 энергии — 99 ₽", "rub": 99, "energy": 1200, "stars": 75},
    "topup_3000": {"label": "✨ 3 000 энергии — 299 ₽", "rub": 299, "energy": 3000, "stars": 220},
    "topup_5000": {"label": "💎 5 000 энергии — 500 ₽", "rub": 500, "energy": 5000, "stars": 350},
    "topup_10000": {"label": "👑 10 000 энергии — 1000 ₽", "rub": 1000, "energy": 10000, "stars": 700},
}

# Легаси-алиасы для уже созданных ссылок/инвойсов в чатах юзеров:
# старый ключ тарифа и старые цены 490/990 до выравнивания прайса.
LEGACY_TARIFF_ALIASES: dict[str, str] = {"all": "topup_3000"}
LEGACY_RUB_TO_TARIFF: dict[int, str] = {490: "topup_5000", 990: "topup_10000"}


def normalize_tariff_key(tariff_key) -> str:
    key = str(tariff_key or "").strip()
    return LEGACY_TARIFF_ALIASES.get(key, key)


def get_tariff(tariff_key) -> Optional[dict]:
    return ENERGY_TARIFFS.get(normalize_tariff_key(tariff_key))


def resolve_tariff_energy(tariff_key=None, amount_rub: Optional[int] = None) -> Optional[int]:
    """Энергия строго из серверного конфига тарифов: сначала по ключу тарифа,
    затем по точному совпадению суммы с рублёвой ценой тарифа (включая
    легаси-цены 490/990 для уже созданных инвойсов). None - тариф не найден."""
    tariff = get_tariff(tariff_key)
    if tariff:
        return int(tariff["energy"])
    if amount_rub is not None:
        legacy_key = LEGACY_RUB_TO_TARIFF.get(int(amount_rub))
        if legacy_key:
            return int(ENERGY_TARIFFS[legacy_key]["energy"])
        for candidate in ENERGY_TARIFFS.values():
            if int(candidate["rub"]) == int(amount_rub):
                return int(candidate["energy"])
    return None


def _tg_return_url() -> str:
    username = os.getenv("TG_BOT_USERNAME", "").strip().lstrip("@")
    return f"https://t.me/{username}" if username else "https://t.me/"


def is_lavatop_configured() -> bool:
    return bool(os.getenv("LAVATOP_API_KEY", "").strip())


def lava_offer_configured(tariff_key: str) -> bool:
    """Есть ли отдельный оффер Lava для тарифа (решение владельца 2026-12:
    Lava подключена только на topup_5000/topup_10000 из-за минималки $5).
    LAVATOP_DEFAULT_OFFER_ID намеренно не считается: единый оффер на все
    тарифы задеплоил бы полный пакет за цену младшего."""
    env_name = f"LAVATOP_OFFER_{normalize_tariff_key(tariff_key).upper()}"
    return bool(os.getenv(env_name, "").strip())


async def create_tg_yookassa_payment(
    *,
    amount_rub: int,
    description: str,
    account_id: str,
    tg_id: int,
    energy_amount: int,
    tariff_key: str = "",
) -> Optional[str]:
    """Создаёт платёж в ЮKassa с возвратом в Telegram-бота."""
    shop_id = os.getenv("YOOKASSA_SHOP_ID", "").strip()
    secret_key = os.getenv("YOOKASSA_SECRET_KEY", "").strip()
    if not shop_id or not secret_key:
        logger.error("YOOKASSA_SHOP_ID или YOOKASSA_SECRET_KEY не настроены")
        return None

    payload = {
        "amount": {"value": f"{amount_rub}.00", "currency": "RUB"},
        "confirmation": {"type": "redirect", "return_url": _tg_return_url()},
        "capture": True,
        "description": description[:128],
        "metadata": {
            "platform": "tg",
            "account_id": str(account_id),
            "tg_id": str(tg_id),
            "energy_amount": str(int(energy_amount)),
            "tariff_key": str(tariff_key or ""),
        },
    }
    headers = {
        "Content-Type": "application/json",
        "Idempotence-Key": str(uuid.uuid4()),
    }

    try:
        async with ClientSession() as session:
            async with session.post(
                "https://api.yookassa.ru/v3/payments",
                json=payload,
                headers=headers,
                auth=BasicAuth(shop_id, secret_key),
                timeout=15,
            ) as resp:
                if resp.status in (200, 201):
                    data = await resp.json()
                    return (data.get("confirmation") or {}).get("confirmation_url")
                err = await resp.text()
                logger.error(f"TG Yookassa create error {resp.status}: {err}")
    except Exception as e:
        logger.error(f"TG Yookassa request exception: {e}")
    return None


async def create_tg_lavatop_invoice(
    *,
    tariff_key: str,
    account_id: str,
    tg_id: int,
    energy_amount: int,
    email: str = "",
) -> Optional[str]:
    """Создаёт счёт на оплату через Lava.top API v2."""
    api_key = os.getenv("LAVATOP_API_KEY", "").strip()
    if not api_key:
        return None

    env_offer_name = f"LAVATOP_OFFER_{tariff_key.upper()}"
    offer_id = os.getenv(env_offer_name, "").strip() or os.getenv("LAVATOP_DEFAULT_OFFER_ID", "").strip()
    if not offer_id:
        logger.warning(f"Не задан {env_offer_name} или LAVATOP_DEFAULT_OFFER_ID для Lava.top")
        return None

    api_url = os.getenv("LAVATOP_API_URL", "https://gate.lava.top/api/v2/invoice").strip()
    currency = os.getenv("LAVATOP_CURRENCY", "USD").strip().upper()
    buyer_email = (email or "").strip() or f"tg_{tg_id}@antitaro.app"

    payload = {
        "email": buyer_email,
        "offerId": offer_id,
        "currency": currency,
        "buyerLanguage": "RU",
        "clientUtm": {
            "utm_source": "tg",
            "utm_medium": str(account_id),
            "utm_campaign": str(tg_id),
            "utm_content": str(int(energy_amount)),
            "utm_term": str(tariff_key),
        },
    }
    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": api_key,
    }

    try:
        async with ClientSession() as session:
            async with session.post(api_url, json=payload, headers=headers, timeout=15) as resp:
                if resp.status in (200, 201):
                    data = await resp.json()
                    return data.get("paymentUrl") or data.get("url")
                err = await resp.text()
                logger.error(f"Lava.top create invoice error {resp.status}: {err}")
    except Exception as e:
        logger.error(f"Lava.top request exception: {e}")
    return None


async def _credit_tg_payment(
    bot: Bot,
    *,
    payment_id: str,
    account_id: str,
    tg_id: int,
    energy_amount: int,
    provider: str,
    amount_label: str,
    notify_user: bool = True,
    tariff_key: str = "",
) -> bool:
    """Идемпотентно начисляет энергию на единый account_id и уведомляет пользователя в TG.

    Спринт P1-2: энергия - из серверного конфига тарифов по tariff_key
    (payload/metadata провайдера доверяем только как указатель на тариф),
    зачисление - одна атомарная RPC credit_payment_atomic. Пока RPC не
    применена в Supabase (credit_payment_atomic вернёт failed), легаси-путь
    is_processed -> add_energy -> mark работает как раньше."""
    resolved_energy = resolve_tariff_energy(tariff_key) if tariff_key else None
    if resolved_energy is not None:
        energy_amount = resolved_energy

    try:
        user = await get_user_by_account_id(account_id, strict=True)
        if not user:
            logger.warning(f"Payment {payment_id} for unknown account_id={account_id}")
            return False

        rpc_status = await credit_payment_atomic(payment_id, str(account_id), int(energy_amount))
        if rpc_status == "already_processed":
            logger.warning(f"Payment {payment_id} already processed (atomic RPC)")
            return True
        if rpc_status == "failed":
            # RPC недоступна (ещё не применена в Supabase) - легаси-путь
            if await is_payment_processed(payment_id):
                logger.warning(f"Payment {payment_id} already processed (DB, legacy path)")
                return True
            if not await add_energy_by_account(account_id, energy_amount):
                return False
            if not await mark_payment_as_processed(payment_id):
                logger.error(
                    f"Payment {payment_id}: энергия начислена, но mark_payment_as_processed не прошёл - "
                    "возможен дубль при ретрае до применения credit_payment_atomic в Supabase"
                )

        # Начисление 20% реферальной комиссии пригласившему
        purchased_sec = user.get("purchased_sections") or {}
        ref_id = purchased_sec.get("referrer_id")
        if ref_id:
            ref_bonus = int(energy_amount * 0.20)
            if ref_bonus > 0:
                try:
                    from database import get_user, get_user_by_tg

                    ref_user = await get_user_by_tg(int(ref_id)) or await get_user(int(ref_id))
                    if ref_user and ref_user.get("account_id"):
                        await add_energy_by_account(str(ref_user["account_id"]), ref_bonus)
                        if ref_user.get("tg_id"):
                            await bot.send_message(
                                chat_id=int(ref_user["tg_id"]),
                                text=f"👥 <b>Реферальный бонус!</b>\nТвой друг пополнил баланс — тебе начислено <b>+{ref_bonus} ✨</b> (20%).",
                            )
                except Exception as re_err:
                    logger.debug(f"TG referral commission error: {re_err}")
        try:
            await add_event(
                user.get("vk_id") or tg_id,
                "payment_success",
                {"provider": provider, "amount": amount_label, "energy": energy_amount, "platform": "tg"},
            )
        except Exception:
            pass
        if notify_user:
            try:
                await bot.send_message(
                    chat_id=tg_id,
                    text=(
                        f"💎 <b>Оплата прошла успешно!</b>\n\n"
                        f"Начислено: <b>+{energy_amount} ✨</b>\n"
                        f"Платёж: {html.escape(str(amount_label))} ({html.escape(str(provider))})"
                    ),
                )
            except Exception as e:
                logger.warning(f"Failed to notify tg_id={tg_id} about payment {payment_id}: {e}")
        return True
    finally:
        pass


async def tg_yookassa_webhook(request: web.Request) -> web.Response:
    """Webhook ЮKassa для Telegram-сервиса."""
    forwarded_ip = request.headers.get("X-Forwarded-For") or request.remote or ""
    client_ip = forwarded_ip.split(",")[-1].strip()
    if not verify_yookassa_ip(client_ip):
        logger.warning(f"Unauthorized TG Yookassa webhook IP: {client_ip}")
        return web.Response(status=403, text="Access Denied")

    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    payment_obj = data.get("object") or {}
    payment_id = payment_obj.get("id")
    if not payment_id:
        return web.Response(status=400, text="Missing payment id")

    verified = await verify_yookassa_payment(payment_id)
    if verified is None:
        return web.Response(status=503, text="Verification unavailable")

    if data.get("event") == "payment.succeeded" and verified.get("status") == "succeeded":
        metadata = verified.get("metadata") or {}
        account_id = metadata.get("account_id")
        tg_id_str = metadata.get("tg_id")
        if not account_id or not tg_id_str:
            return web.Response(status=200, text="Ignored non-TG payment")

        try:
            tg_id = int(tg_id_str)
            amount_rub = int(float((verified.get("amount") or {}).get("value", "0")))
        except (ValueError, TypeError):
            logger.warning(f"Invalid YooKassa metadata numbers for {payment_id}")
            return web.Response(status=400, text="Invalid metadata")

        # Энергия строго из серверного конфига тарифов (спринт P1-2):
        # по tariff_key из metadata инвойса, иначе по точной сумме платежа.
        # metadata.energy_amount больше не источник правды.
        tariff_key = str(metadata.get("tariff_key") or "")
        energy = resolve_tariff_energy(tariff_key, amount_rub)
        if energy is None:
            logger.warning(
                f"YooKassa payment {payment_id}: сумма {amount_rub} ₽ не совпала ни с одним тарифом"
            )
            return web.Response(status=400, text="Unknown tariff amount")
        if energy <= 0:
            return web.Response(status=400, text="Invalid energy")

        bot: Bot = request.app["tg_bot"]
        ok = await _credit_tg_payment(
            bot,
            payment_id=f"yk_{payment_id}",
            account_id=str(account_id),
            tg_id=tg_id,
            energy_amount=energy,
            provider="ЮKassa",
            amount_label=f"{amount_rub} ₽",
            tariff_key=tariff_key,
        )
        if not ok:
            return web.Response(status=500, text="Credit failed")

    return web.Response(status=200, text="OK")


async def tg_lavatop_webhook(request: web.Request) -> web.Response:
    """Webhook Lava.top для Telegram-сервиса."""
    expected_secret = os.getenv("LAVATOP_WEBHOOK_SECRET", "").strip()
    if not expected_secret:
        logger.error("LAVATOP_WEBHOOK_SECRET is not configured")
        return web.Response(status=503, text="Webhook not configured")

    provided = (
        request.headers.get("X-Api-Key")
        or request.headers.get("X-Webhook-Secret")
        or ""
    ).strip()
    if not hmac.compare_digest(provided, expected_secret):
        logger.warning("Unauthorized Lava.top webhook attempt")
        return web.Response(status=403, text="Access Denied")

    try:
        data = await request.json()
    except Exception:
        return web.Response(status=400, text="Invalid JSON")

    event_type = (data.get("eventType") or data.get("status") or "").lower()
    if event_type not in ("payment.success", "completed", "paid", "succeeded"):
        return web.Response(status=200, text="OK")

    contract_id = str(data.get("contractId") or data.get("id") or "")
    utm = data.get("clientUtm") or {}
    account_id = utm.get("utm_medium")
    tg_id_str = utm.get("utm_campaign")
    energy_str = utm.get("utm_content")
    tariff_key = str(utm.get("utm_term") or "").strip()

    if not contract_id or not account_id or not tg_id_str:
        logger.warning(f"Lava.top webhook missing required UTM/id fields: {contract_id}")
        return web.Response(status=200, text="Missing metadata")

    try:
        tg_id = int(tg_id_str)
        energy = int(energy_str or 0)
    except (ValueError, TypeError):
        logger.warning(f"Invalid Lava.top UTM numeric fields for {contract_id}")
        return web.Response(status=400, text="Invalid UTM numbers")

    allowed_energies = {int(t["energy"]) for t in ENERGY_TARIFFS.values()}
    tariff_key = normalize_tariff_key(tariff_key)
    if tariff_key:
        tariff = ENERGY_TARIFFS.get(tariff_key)
        if not tariff or energy != int(tariff["energy"]):
            logger.warning(f"Lava.top tariff mismatch for {contract_id}: tariff={tariff_key}, energy={energy}")
            return web.Response(status=400, text="Invalid tariff or energy")
    elif energy not in allowed_energies:
        logger.warning(f"Lava.top disallowed energy amount for {contract_id}: {energy}")
        return web.Response(status=400, text="Invalid energy")

    amount = data.get("amount") or ""
    currency = data.get("currency") or ""
    bot: Bot = request.app["tg_bot"]
    ok = await _credit_tg_payment(
        bot,
        payment_id=f"lava_{contract_id}",
        account_id=str(account_id),
        tg_id=tg_id,
        energy_amount=energy,
        provider="Lava.top",
        amount_label=f"{amount} {currency}".strip(),
        tariff_key=tariff_key,
    )
    if not ok:
        return web.Response(status=500, text="Credit failed")
    return web.Response(status=200, text="OK")
