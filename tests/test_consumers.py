import inventory.consumer as inventory_consumer
import payment.consumer as payment_consumer
from inventory.main import Product
from payment.main import Order


def test_inventory_consumer_decrements_stock(redis_conn, monkeypatch):
    # Wire consumer/module globals to test Redis.
    monkeypatch.setattr(inventory_consumer, "redis", redis_conn)
    Product.Meta.database = redis_conn

    p = Product(name="Gadget", price=5.0, quantity=5)
    p.save()

    redis_conn.xadd(
        inventory_consumer.ORDER_COMPLETED_STREAM,
        {"pk": "o1", "product_id": p.pk, "quantity": "2"},
        id="*",
    )

    processed = inventory_consumer.process_once(count=10, block_ms=1)
    assert processed == 1

    p2 = Product.get(p.pk)
    assert p2.quantity == 3


def test_inventory_consumer_emits_refund_when_insufficient(redis_conn, monkeypatch):
    monkeypatch.setattr(inventory_consumer, "redis", redis_conn)
    Product.Meta.database = redis_conn

    p = Product(name="Gadget", price=5.0, quantity=1)
    p.save()

    redis_conn.xadd(
        inventory_consumer.ORDER_COMPLETED_STREAM,
        {"pk": "o2", "product_id": p.pk, "quantity": "999"},
        id="*",
    )

    processed = inventory_consumer.process_once(count=10, block_ms=1)
    assert processed == 1
    assert redis_conn.xlen(inventory_consumer.REFUND_STREAM) == 1


def test_payment_consumer_marks_order_refunded(redis_conn, monkeypatch):
    monkeypatch.setattr(payment_consumer, "redis", redis_conn)
    Order.Meta.database = redis_conn

    o = Order(
        product_id="p1",
        price=10.0,
        fee=2.0,
        total=12.0,
        quantity=1,
        status="completed",
    )
    o.save()

    redis_conn.xadd(
        payment_consumer.REFUND_STREAM,
        {"pk": o.pk},
        id="*",
    )

    processed = payment_consumer.process_once(count=10, block_ms=1)
    assert processed == 1

    o2 = Order.get(o.pk)
    assert o2.status == "refunded"

