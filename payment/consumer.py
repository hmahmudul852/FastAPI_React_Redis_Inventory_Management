"""
Redis Streams consumer for the payment service.

Listens for refund requests and marks the associated order as refunded.
"""

from __future__ import annotations

import os
import time
from typing import Any, Mapping

# Support running either:
# - as a module from the project root: `python -m payment.consumer`
# - as a script from the service folder: `cd payment && python consumer.py`
try:
    from payment.main import Order, redis  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    from main import Order, redis  # type: ignore

try:
    from redis.exceptions import ResponseError
except Exception:  # pragma: no cover
    ResponseError = Exception


REFUND_STREAM = os.getenv("REFUND_STREAM", "refund_order")
GROUP = os.getenv("PAYMENT_CONSUMER_GROUP", "payment-group")
CONSUMER = os.getenv("PAYMENT_CONSUMER_NAME", "payment-consumer")


def ensure_group() -> None:
    """Create the consumer group if it doesn't already exist."""
    try:
        redis.xgroup_create(REFUND_STREAM, GROUP, id="0-0", mkstream=True)
    except ResponseError as exc:
        if "BUSYGROUP" not in str(exc):
            raise


def _process_refund(fields: Mapping[str, Any]) -> str:
    """
    Mark order as refunded.

    Returns:
    - "refunded": order updated
    - "ignored": malformed message ignored
    """
    order_pk = fields.get("pk") or fields.get("order_id")
    if not order_pk:
        return "ignored"

    try:
        order = Order.get(str(order_pk))
    except Exception:
        # Order might have been deleted or never existed; ignore to avoid retries forever.
        return "ignored"

    order.status = "refunded"
    order.save()
    return "refunded"


def process_once(*, count: int = 10, block_ms: int = 1000) -> int:
    """Read and process up to `count` refund messages once."""
    ensure_group()

    results = redis.xreadgroup(
        groupname=GROUP,
        consumername=CONSUMER,
        streams={REFUND_STREAM: ">"},
        count=count,
        block=block_ms,
    )

    processed = 0
    for _stream_name, messages in results or []:
        for message_id, fields in messages:
            outcome = _process_refund(fields)
            if outcome in {"refunded", "ignored"}:
                redis.xack(REFUND_STREAM, GROUP, message_id)
                processed += 1

    return processed


def run_forever() -> None:
    """Run the consumer loop indefinitely."""
    ensure_group()

    while True:
        processed = 0
        try:
            processed = process_once(count=10, block_ms=1000)
        except Exception as exc:  # pragma: no cover
            print(str(exc))

        if processed == 0:
            time.sleep(0.2)


if __name__ == "__main__":
    run_forever()
