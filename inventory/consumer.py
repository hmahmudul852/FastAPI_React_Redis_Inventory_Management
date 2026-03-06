"""
Redis Streams consumer for the inventory service.

Listens to "order completed" events and decrements product inventory. If the
product does not exist or inventory is insufficient, a refund event is emitted.
"""

from __future__ import annotations

import os
import time
from typing import Any, Mapping

# Support running either:
# - as a module from the project root: `python -m inventory.consumer`
# - as a script from the service folder: `cd inventory && python consumer.py`
try:
    from inventory.main import Product, redis  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    from main import Product, redis  # type: ignore

try:
    # redis-py exception type (also used by fakeredis in tests)
    from redis.exceptions import ResponseError
except Exception:  # pragma: no cover
    ResponseError = Exception


ORDER_COMPLETED_STREAM = os.getenv("ORDER_COMPLETED_STREAM", "order_completed")
REFUND_STREAM = os.getenv("REFUND_STREAM", "refund_order")

GROUP = os.getenv("INVENTORY_CONSUMER_GROUP", "inventory-group")
CONSUMER = os.getenv("INVENTORY_CONSUMER_NAME", "inventory-consumer")


def ensure_group() -> None:
    """Create the consumer group if it doesn't already exist."""
    try:
        redis.xgroup_create(ORDER_COMPLETED_STREAM, GROUP, id="0-0", mkstream=True)
    except ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise


def _emit_refund(fields: Mapping[str, Any]) -> None:
    """
    Publish a refund request to the payment service.

    Expected at minimum: pk (order id). We pass through product_id/quantity
    when present for observability/debugging.
    """
    payload = dict(fields)
    redis.xadd(REFUND_STREAM, payload, id="*")


def _process_completed_order(fields: Mapping[str, Any]) -> str:
    """
    Apply an order completion to inventory.

    Returns:
    - "processed": inventory decremented
    - "refunded": refund event emitted
    - "ignored": malformed message ignored
    """
    product_id = fields.get("product_id")
    if not product_id:
        return "ignored"

    try:
        qty = int(fields.get("quantity", 0))
    except Exception:
        return "ignored"

    if qty <= 0:
        return "ignored"

    try:
        product = Product.get(str(product_id))
    except Exception:
        _emit_refund(fields)
        return "refunded"

    # Prevent negative inventory; trigger refund instead.
    if int(product.quantity) < qty:
        _emit_refund(fields)
        return "refunded"

    product.quantity = int(product.quantity) - qty
    product.save()
    return "processed"


def process_once(*, count: int = 10, block_ms: int = 1000) -> int:
    """
    Read and process up to `count` messages once.

    Returns the number of messages processed/acknowledged.
    """
    ensure_group()

    results = redis.xreadgroup(
        groupname=GROUP,
        consumername=CONSUMER,
        streams={ORDER_COMPLETED_STREAM: ">"},
        count=count,
        block=block_ms,
    )

    processed = 0
    for _stream_name, messages in results or []:
        for message_id, fields in messages:
            outcome = _process_completed_order(fields)
            # Ack only after we either processed it or decided to ignore/refund it.
            if outcome in {"processed", "refunded", "ignored"}:
                redis.xack(ORDER_COMPLETED_STREAM, GROUP, message_id)
                processed += 1

    return processed


def run_forever() -> None:
    """Run the consumer loop indefinitely."""
    ensure_group()

    while True:
        processed = 0
        try:
            processed = process_once(count=10, block_ms=1000)
        except Exception as exc:  # pragma: no cover (runtime safety)
            print(str(exc))

        # Light backoff when there's nothing to do.
        if processed == 0:
            time.sleep(0.2)


if __name__ == "__main__":
    run_forever()
