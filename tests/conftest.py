import os

import fakeredis
import pytest

import inventory.main as inventory_main
import payment.main as payment_main
from inventory.main import Product
from payment.main import Order


@pytest.fixture(autouse=True)
def _test_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Keep tests deterministic and fast.

    - Avoid background task delays.
    - Use predictable stream names.
    """
    monkeypatch.setenv("ORDER_COMPLETE_DELAY_SECONDS", "0")
    monkeypatch.setenv("ORDER_COMPLETED_STREAM", "order_completed")
    monkeypatch.setenv("REFUND_STREAM", "refund_order")


@pytest.fixture()
def redis_conn():
    # `decode_responses=True` matches the app's Redis OM connection.
    return fakeredis.FakeRedis(decode_responses=True)


@pytest.fixture()
def inventory_app(redis_conn, monkeypatch: pytest.MonkeyPatch):
    # Patch module-level redis used by routes.
    monkeypatch.setattr(inventory_main, "redis", redis_conn)
    Product.Meta.database = redis_conn
    return inventory_main.app


@pytest.fixture()
def payment_app(redis_conn, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(payment_main, "redis", redis_conn)
    Order.Meta.database = redis_conn
    return payment_main.app

