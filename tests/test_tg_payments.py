"""Тесты платёжных провайдеров Telegram-бота: ЮKassa, Lava.top и Telegram Stars."""

import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from bots.tg import payments_provider
from bots.tg.handlers import payments as tg_payments


def test_yookassa_ip_allowlist_includes_official_v4_and_v6():
    assert payments_provider.verify_yookassa_ip("185.71.76.1") is True
    assert payments_provider.verify_yookassa_ip("77.75.154.130") is True
    assert payments_provider.verify_yookassa_ip("2a02:5180::1") is True
    assert payments_provider.verify_yookassa_ip("8.8.8.8") is False


@pytest.mark.asyncio
async def test_lavatop_webhook_fails_closed_without_secret(monkeypatch):
    monkeypatch.delenv("LAVATOP_WEBHOOK_SECRET", raising=False)
    req = SimpleNamespace(headers={}, json=AsyncMock(return_value={}), app={})
    resp = await payments_provider.tg_lavatop_webhook(req)
    assert resp.status == 503


@pytest.mark.asyncio
async def test_lavatop_webhook_rejects_arbitrary_energy(monkeypatch):
    secret = f"test-{uuid.uuid4().hex}"
    monkeypatch.setenv("LAVATOP_WEBHOOK_SECRET", secret)
    payload = {
        "eventType": "payment.success",
        "contractId": "c1",
        "clientUtm": {
            "utm_medium": "acc-1",
            "utm_campaign": "100",
            "utm_content": "999999",
            "utm_term": "topup_tripwire",
        },
    }
    req = SimpleNamespace(
        headers={"X-Api-Key": secret},
        json=AsyncMock(return_value=payload),
        app={"tg_bot": AsyncMock()},
    )
    resp = await payments_provider.tg_lavatop_webhook(req)
    assert resp.status == 400


@pytest.mark.asyncio
async def test_credit_tg_payment_unknown_account_fails_without_rpc():
    # Спринт P1-2: Redis-лока в _credit_tg_payment больше нет - атомарность
    # даёт credit_payment_atomic. Для неизвестного account_id RPC не зовём.
    atomic = AsyncMock(return_value="credited")
    with (
        patch.object(payments_provider, "credit_payment_atomic", atomic),
        patch.object(payments_provider, "get_user_by_account_id", AsyncMock(return_value=None)),
    ):
        ok = await payments_provider._credit_tg_payment(
            AsyncMock(),
            payment_id="yk_fail_1",
            account_id="acc-missing",
            tg_id=10,
            energy_amount=1200,
            provider="ЮKassa",
            amount_label="99 ₽",
        )
    assert ok is False
    atomic.assert_not_awaited()


@pytest.mark.asyncio
async def test_credit_tg_payment_already_processed_via_atomic_rpc():
    # Дубль вебхука: RPC говорит already_processed - True без повторного зачисления
    user = {"tg_id": 10, "vk_id": 10, "balance": 0, "purchased_sections": {}}
    with (
        patch.object(payments_provider, "credit_payment_atomic", AsyncMock(return_value="already_processed")),
        patch.object(payments_provider, "get_user_by_account_id", AsyncMock(return_value=user)),
        patch.object(payments_provider, "add_energy_by_account", AsyncMock(return_value=True)) as add_mock,
    ):
        ok = await payments_provider._credit_tg_payment(
            AsyncMock(),
            payment_id="yk_dup_1",
            account_id="acc-1",
            tg_id=10,
            energy_amount=1200,
            provider="ЮKassa",
            amount_label="99 ₽",
            tariff_key="topup_tripwire",
        )
    assert ok is True
    add_mock.assert_not_awaited()


@pytest.mark.asyncio
async def test_stars_pre_checkout_validates_payload_and_amount():
    bad_q = SimpleNamespace(
        invoice_payload="stars:topup_tripwire:acc-1:10",
        currency="XTR",
        total_amount=1,
        from_user=SimpleNamespace(id=10),
        answer=AsyncMock(),
    )
    await tg_payments.on_pre_checkout_query(bad_q)
    bad_q.answer.assert_awaited_once()
    assert bad_q.answer.call_args.kwargs["ok"] is False

    good_q = SimpleNamespace(
        invoice_payload="stars:topup_tripwire:acc-1:10",
        currency="XTR",
        total_amount=75,
        from_user=SimpleNamespace(id=10),
        answer=AsyncMock(),
    )
    await tg_payments.on_pre_checkout_query(good_q)
    good_q.answer.assert_awaited_once_with(ok=True)
