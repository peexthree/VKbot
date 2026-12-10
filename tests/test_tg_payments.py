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
async def test_credit_tg_payment_releases_lock_on_failure():
    fake_redis = SimpleNamespace(set=AsyncMock(return_value=True), delete=AsyncMock())
    with (
        patch.object(payments_provider, "is_payment_processed", AsyncMock(return_value=False)),
        patch.object(payments_provider, "redis_client", fake_redis),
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
    fake_redis.delete.assert_awaited_once_with("tg_pay_lock:yk_fail_1")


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
