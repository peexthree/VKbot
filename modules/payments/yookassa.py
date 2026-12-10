import random
import ipaddress
import json
import os
import uuid
from aiohttp import web, ClientSession, BasicAuth
from loguru import logger

SHOP_ID = os.getenv("YOOKASSA_SHOP_ID")
SECRET_KEY = os.getenv("YOOKASSA_SECRET_KEY")

# Официальные подсети и IP-адреса ЮKassa для валидации запросов
YOOKASSA_TRUSTED_NETWORKS = [
    ipaddress.ip_network("185.71.76.0/27"),
    ipaddress.ip_network("185.71.77.0/27"),
    ipaddress.ip_network("77.75.153.0/25")
]
YOOKASSA_TRUSTED_IPS = [
    ipaddress.ip_address("77.75.156.11"),
    ipaddress.ip_address("77.75.156.35")
]

def verify_yookassa_ip(ip_str: str) -> bool:
    """Проверяет, что вебхук пришел именно от серверов ЮKassa"""
    try:
        client_ip = ipaddress.ip_address(ip_str.strip())
        if client_ip in YOOKASSA_TRUSTED_IPS:
            return True
        for network in YOOKASSA_TRUSTED_NETWORKS:
            if client_ip in network:
                return True
        return False
    except Exception as e:
        logger.error(f"IP validation error: {e}")
        return False

async def verify_yookassa_payment(payment_id: str) -> dict | None:
    """Серверная верификация платежа через API ЮKassa.

    Телу вебхука доверять нельзя: POST с фейковым payment.succeeded
    раньше начислял энергию без оплаты. Возвращаем:
    - dict с данными платежа из API, если API подтвердил платеж
    - None, если платеж не подтвержден или API недоступен
    """
    if not SHOP_ID or not SECRET_KEY:
        logger.error("YOOKASSA_SHOP_ID/YOOKASSA_SECRET_KEY не настроены - верификация невозможна")
        return None
    url = f"https://api.yookassa.ru/v3/payments/{payment_id}"
    try:
        async with ClientSession() as session:
            async with session.get(
                url,
                auth=BasicAuth(SHOP_ID, SECRET_KEY),
                timeout=15
            ) as resp:
                if resp.status == 200:
                    return await resp.json()
                text = await resp.text()
                logger.error(f"Yookassa verification error for {payment_id}: {resp.status} - {text}")
                return None
    except Exception as e:
        logger.exception(f"Exception during Yookassa payment verification: {e}")
        return None

async def create_yookassa_payment(amount: int, description: str, user_id: int, energy_amount: int = None) -> str | None:
    """Создаёт платёж в ЮKassa и возвращает URL для перенаправления.

    energy_amount - ожидаемое начисление энергии, сохраняется в metadata,
    чтобы вебхук начислял ровно то, что обещано кнопкой (а не amount*10).
    """
    if not SHOP_ID or not SECRET_KEY:
        logger.error("YOOKASSA_SHOP_ID или YOOKASSA_SECRET_KEY не настроены в .env")
        return None

    idempotency_key = str(uuid.uuid4())
    metadata = {"user_id": str(user_id)}
    if energy_amount:
        metadata["energy_amount"] = str(int(energy_amount))

    payload = {
        "amount": {
            "value": f"{amount}.00",
            "currency": "RUB"
        },
        "confirmation": {
            "type": "redirect",
            "return_url": f"https://vk.com/im?sel={user_id}"
        },
        "capture": True,
        "description": description[:128],
        "metadata": metadata
    }

    headers = {
        "Content-Type": "application/json",
        "Idempotence-Key": idempotency_key
    }

    async with ClientSession() as session:
        try:
            async with session.post(
                "https://api.yookassa.ru/v3/payments",
                json=payload,
                headers=headers,
                auth=BasicAuth(SHOP_ID, SECRET_KEY),
                timeout=15
            ) as resp:
                if resp.status in [200, 201]:
                    data = await resp.json()
                    return data["confirmation"]["confirmation_url"]
                else:
                    text = await resp.text()
                    logger.error(f"Yookassa API error: {resp.status} - {text}")
                    return None
        except Exception as e:
            logger.exception(f"Exception during Yookassa payment creation: {e}")
            return None

async def yookassa_webhook(request: web.Request):
    """Webhook приемник платежей ЮKassa: IP-фильтр + обязательная серверная верификация"""
    # За реверс-прокси (Render) реальный IP клиента - ПОСЛЕДНИЙ элемент цепочки
    # X-Forwarded-For (добавленный доверенным прокси). Первый элемент клиент
    # может подделать сам.
    forwarded_ip = request.headers.get("X-Forwarded-For") or request.remote or ""
    client_ip = forwarded_ip.split(",")[-1].strip()
    if not verify_yookassa_ip(client_ip):
        logger.warning(f"Unauthorized Yookassa webhook attempt from IP: {client_ip}")
        return web.Response(status=403, text="Access Denied")

    try:
        data = await request.json()
    except Exception as e:
        logger.error(f"Failed to parse Yookassa JSON payload: {e}")
        return web.Response(status=400, text="Invalid JSON")

    event = data.get("event")
    payment_obj = data.get("object", {})
    payment_id = payment_obj.get("id")

    if not payment_id:
        return web.Response(status=400, text="Missing payment id")

    # КРИТИЧНО (аудит 2026-11): телу вебхука не доверяем. Запрашиваем платеж
    # через API ЮKassa. Если API недоступен - возвращаем 503, ЮKassa повторит
    # доставку позже (идемпотентность обеспечена ниже).
    verified = await verify_yookassa_payment(payment_id)
    if verified is None:
        logger.error(f"Cannot verify payment {payment_id} via Yookassa API - returning 503 for retry")
        return web.Response(status=503, text="Verification unavailable")

    if verified.get("status") != "succeeded":
        logger.warning(
            f"Payment {payment_id} is not succeeded per API (status={verified.get('status')}) - ignoring webhook"
        )
        return web.Response(status=200, text="OK")

    metadata = verified.get("metadata", {}) or {}
    amount_value = verified.get("amount", {}).get("value", "0")

    # Безопасное логирование (без PII) - только данные из верифицированного API
    safe_log_data = {
        "event": event,
        "id": payment_id,
        "status": verified.get("status"),
        "amount": amount_value,
        "metadata": metadata
    }
    logger.info(f"Yookassa webhook verified: {safe_log_data}")

    if event == "payment.succeeded" and verified.get("status") == "succeeded":
        if metadata.get("platform") == "tg":
            account_id = metadata.get("account_id")
            tg_id_str = metadata.get("tg_id")
            if not account_id or not tg_id_str:
                logger.error(f"Yookassa TG payment {payment_id} missing account_id/tg_id")
                return web.Response(status=200)

            from database import (
                add_energy_by_account,
                add_event,
                credit_payment_atomic,
                get_user_by_account_id,
                is_payment_processed,
                mark_payment_as_processed,
            )

            yk_key = f"yk_{payment_id}"
            user = await get_user_by_account_id(str(account_id), strict=True)
            if not user:
                logger.warning(f"TG payment {payment_id} for non-existent account_id={account_id}")
                return web.Response(status=200)

            amount_rub = int(float(amount_value))
            # Энергия из серверного конфига тарифов TG (спринт P1-2), не из metadata
            from bots.tg.payments_provider import resolve_tariff_energy
            energy_bonus = resolve_tariff_energy(metadata.get("tariff_key") or "", amount_rub)
            if energy_bonus is None:
                try:
                    energy_bonus = int(metadata.get("energy_amount")) if metadata.get("energy_amount") else amount_rub * 10
                except (ValueError, TypeError):
                    energy_bonus = amount_rub * 10

            # Атомарно: claim + начисление одной транзакцией (P1-2).
            # RPC недоступна до применения SQL в Supabase - легаси-путь.
            rpc_status = await credit_payment_atomic(yk_key, str(account_id), int(energy_bonus))
            if rpc_status == "already_processed":
                logger.warning(f"TG payment {payment_id} already processed (atomic RPC)")
                return web.Response(status=200)
            credited = rpc_status == "credited"
            if not credited:
                if await is_payment_processed(yk_key):
                    logger.warning(f"TG payment {payment_id} already processed (DB check, legacy)")
                    return web.Response(status=200)
                credited = await add_energy_by_account(str(account_id), energy_bonus)
                if credited:
                    await mark_payment_as_processed(yk_key)

            if credited:
                try:
                    await add_event(
                        user.get("vk_id") or int(tg_id_str),
                        "payment_success",
                        {"provider": "ЮKassa", "amount": f"{amount_rub} ₽", "energy": energy_bonus, "platform": "tg"},
                    )
                except Exception:
                    pass
                tg_token = os.getenv("TG_BOT_TOKEN", "").strip()
                if tg_token:
                    try:
                        async with ClientSession() as tg_sess:
                            await tg_sess.post(
                                f"https://api.telegram.org/bot{tg_token}/sendMessage",
                                json={
                                    "chat_id": int(tg_id_str),
                                    "text": (
                                        f"💎 <b>Оплата прошла успешно!</b>\n\n"
                                        f"Начислено: <b>+{energy_bonus} ✨</b>\n"
                                        f"Платёж: {amount_rub} ₽ (ЮKassa)"
                                    ),
                                    "parse_mode": "HTML",
                                },
                                timeout=10,
                            )
                    except Exception as e:
                        logger.warning(f"Failed to notify TG user {tg_id_str}: {e}")
                logger.info(f"ЮKassa TG УСПЕХ: +{energy_bonus} ✨ для account_id={account_id}")
            else:
                # Раньше 200 при провале начисления терял платёж навсегда - 503 для ретрая ЮKassa
                logger.error(f"ЮKassa TG: зачисление не прошло для account_id={account_id} - 503, ждём повторную доставку")
                return web.Response(status=503, text="Credit failed, retry later")
            return web.Response(status=200)

        user_id_str = metadata.get("user_id")

        if not user_id_str:
            logger.error(f"Yookassa missing user_id in metadata for payment {payment_id}")
            return web.Response(status=200)

        try:
            user_id = int(user_id_str)
        except (ValueError, TypeError):
            logger.error(f"Invalid user_id format in metadata: {user_id_str}")
            return web.Response(status=200)

        # Проверка на дубликаты (БД + Redis для скорости)
        from database import add_energy, add_event, is_first_payment, get_user, is_payment_processed, mark_payment_as_processed
        from cache import redis_client

        # 1. Проверка в БД (постоянная защита)
        if await is_payment_processed(payment_id):
            logger.warning(f"Payment {payment_id} already processed (DB check)")
            return web.Response(status=200)

        # 2. Redis lock (защита от одновременных запросов)
        lock_key = f"yookassa_lock:{payment_id}"
        if not await redis_client.set(lock_key, "1", ex=60, nx=True):
            logger.warning(f"Payment {payment_id} is being processed right now (Redis lock)")
            return web.Response(status=200)

        # 3. Валидация существования пользователя
        user = await get_user(user_id)
        if not user:
            logger.warning(f"Unauthorized payment attempt for non-existent user_id: {user_id}")
            return web.Response(status=200)

        amount_rub = int(float(amount_value))

        # Энергия из серверного набора пакетов пополнения VK (спринт P1-2):
        # metadata доверяем только если значение совпало с известным тарифом
        # (скидочные abandoned-инвойсы несут полную энергию пакета при меньшей
        # сумме - они проходят по этому же множеству), иначе курс 10 за 1 ₽.
        _known_topup_energies = {1200, 5000, 10000, 50000}
        try:
            _meta_energy = int(metadata.get("energy_amount")) if metadata.get("energy_amount") else 0
        except (ValueError, TypeError):
            _meta_energy = 0
        energy_bonus = _meta_energy if _meta_energy in _known_topup_energies else amount_rub * 10

        # Hook&Pay: если у пользователя неоплаченный тизер разбора, из начисления
        # вычитается недостающая стоимость услуги (иначе юзер получал полный
        # текст разбора И всю начисленную энергию - двойная ценность за одну оплату)
        from cache import get_pending_teaser, pop_pending_teaser
        teaser = await get_pending_teaser(user_id)
        net_energy = energy_bonus
        if teaser:
            try:
                shortfall = int(teaser.get("shortfall", 0))
                net_energy = max(0, energy_bonus - shortfall)
            except (ValueError, TypeError):
                net_energy = energy_bonus

        # Атомарное начисление (спринт P1-2): одна RPC credit_payment_atomic,
        # если у юзера есть единый account_id. Ключ тот же yk_-префикс, что у
        # TG-ветки: один платёж не зачислится дважды через оба роута.
        # RPC недоступна до применения SQL - легаси add_energy + mark.
        from database import credit_payment_atomic as _credit_atomic_vk
        _credited = False
        if user.get("account_id"):
            _rpc_status = await _credit_atomic_vk(f"yk_{payment_id}", str(user["account_id"]), int(net_energy))
            if _rpc_status == "already_processed":
                logger.warning(f"Payment {payment_id} already processed (atomic RPC)")
                return web.Response(status=200)
            _credited = _rpc_status == "credited"
        if not _credited:
            _credited = await add_energy(user_id, net_energy)
            if _credited:
                await mark_payment_as_processed(payment_id)

        if _credited:

            logger.info(f"ЮKassa УСПЕХ: Начислено {net_energy} энергии пользователю vk_id={user_id} (payment {amount_rub} RUB)")

            # Тизер закрывается только после успешного начисления
            if teaser:
                await pop_pending_teaser(user_id)
                # Снимаем пометку тизера с сохраненного текста, чтобы бесплатный
                # gen_pdf больше не мог отдать его как платный разбор
                from database import update_user
                await update_user(user_id, {"latest_reading_data": {}})

            # Начисление 20% комиссии партнеру в реферальной системе Синдикат
            purchased_sec = user.get("purchased_sections", {}) or {}
            referrer_id = purchased_sec.get("referrer_id")
            if referrer_id:
                ref_energy = int(amount_rub * 0.20 * 10)  # 20% от рублей, по курсу 10 ✨ = 1 ₽
                if ref_energy > 0:
                    from database import add_energy as add_ref_energy
                    if await add_ref_energy(referrer_id, ref_energy):
                        await add_event(referrer_id, "referral_revenue_bonus", {
                            "referee_id": user_id,
                            "amount_rub": amount_rub,
                            "energy_reward": ref_energy
                        })
                        try:
                            from modules.bot_init import bot
                            ref_push = f"💸 МОЙ КРУГ: Твой адепт пополнил баланс на {amount_rub} ₽! Тебе зачислено +{ref_energy} ✨ Энергии (20% от суммы)."
                            await bot.api.messages.send(
                                peer_id=referrer_id,
                                message=ref_push,
                                random_id=random.getrandbits(63)
                            )
                        except Exception as e:
                            logger.error(f"Failed to send referral revenue notification: {e}")

            # Проверка незавершенного разбора (Hook & Pay teaser)
            latest_reading = user.get("latest_reading_text")
            has_pending_teaser = bool(latest_reading)

            # Логгируем событие в таблицу events
            ev_metadata = {
                "payment_id": payment_id,
                "amount": amount_rub,
                "energy_credited": net_energy,
                "payment_method": "yookassa"
            }
            await add_event(user_id, "energy_purchased", ev_metadata)
            await add_event(user_id, "yookassa_transaction", ev_metadata)

            if await is_first_payment(user_id):
                await add_event(user_id, "first_payment", ev_metadata)

            # Уведомление пользователю (через инлайн-кнопку для пуша)
            try:
                from modules.bot_init import bot
                from modules.utils.consts import SKIN_DISPLAY_NAMES
                active_skin = user.get("active_skin", "olesya")
                character_name = SKIN_DISPLAY_NAMES.get(active_skin, "Твой Проводник")

                if has_pending_teaser:
                    push_text = (
                        f"✨ ЗАВЕСА СНЯТА - ВОТ ТВОЙ ПОЛНЫЙ РАЗБОР:\n\n"
                        f"{latest_reading}"
                    )
                    from database import update_user
                    await update_user(user_id, {"latest_reading_text": None})
                else:
                    push_text = f"✨ БАЛАНС ПОПОЛНЕН! ✨\nЗачислено {net_energy} Энергии звезд за оплату {amount_rub} RUB.\n{character_name} приветствует тебя!"

                # Ручное создание клавиатуры во избежание циклического импорта
                keyboard = {
                    "one_time": False,
                    "inline": True,
                    "buttons": [[{
                        "action": {
                            "type": "callback",
                            "label": "🏠 ГЛАВНОЕ МЕНЮ",
                            "payload": json.dumps({"cmd": "main_menu"})
                        },
                        "color": "primary"
                    }]]
                }

                await bot.api.messages.send(
                    peer_id=user_id,
                    message=push_text,
                    random_id=random.getrandbits(63),
                    keyboard=json.dumps(keyboard)
                )
            except Exception as push_err:
                logger.error(f"Failed to send VK payment push notification: {push_err}")
        else:
            # FIX (аудит 2026-11-10): при неудачном начислении отвечаем 503 -
            # ЮKassa повторит доставку. Раньше возвращался 200, платёж не
            # помечался обработанным, начисление терялось навсегда
            logger.error(f"ЮKassa: add_energy не сработал для {user_id} ({net_energy} ✨, payment {payment_id}) - 503, ждём повторную доставку")
            return web.Response(status=503, text="Credit failed, retry later")

    return web.Response(status=200, text="OK")
