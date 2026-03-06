import os
import time
from pathlib import Path
from typing import Any

import requests
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from redis_om import get_redis_connection, HashModel
from pydantic import BaseModel, conint

try:
    # Optional convenience for local development.
    from dotenv import load_dotenv
except Exception:  # pragma: no cover
    load_dotenv = None

if load_dotenv:
    # Load `payment/.env` (and optionally project-root `.env` if present).
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)
    load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env", override=False)

app = FastAPI(title="Payment Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv("CORS_ALLOW_ORIGINS", "http://localhost:3000").split(",")
        if origin.strip()
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

def _get_redis_connection():
    """
    Create a Redis connection for Redis OM models.

    Expected environment variables:
    - REDIS_HOST (default: localhost)
    - REDIS_PORT (default: 6379)
    - REDIS_PASSWORD (optional)
    """
    host = os.getenv("REDIS_HOST", "localhost")
    port = int(os.getenv("REDIS_PORT", "6379"))
    password = os.getenv("REDIS_PASSWORD")

    return get_redis_connection(
        host=host,
        port=port,
        password=password,
        decode_responses=True,
    )


redis = _get_redis_connection()

# Stream names used for inter-service communication.
ORDER_COMPLETED_STREAM = os.getenv("ORDER_COMPLETED_STREAM", "order_completed")


class Order(HashModel):
    product_id: str
    price: float
    fee: float
    total: float
    quantity: int
    status: str  # pending, completed, refunded

    class Meta:
        database = redis
        model_key_prefix = "payment"


@app.get("/orders/{pk}")
def get(pk: str):
    try:
        return _serialize_order(Order.get(pk))
    except Exception:
        raise HTTPException(status_code=404, detail="Order not found")


def _serialize_order(order: Order) -> dict[str, Any]:
    """Stable JSON shape for API responses."""
    return {
        "id": order.pk,
        "product_id": order.product_id,
        "price": order.price,
        "fee": order.fee,
        "total": order.total,
        "quantity": order.quantity,
        "status": order.status,
    }


class OrderCreate(BaseModel):
    """Request model for creating an order."""

    id: str
    quantity: conint(gt=0)


@app.post("/orders")
def create(order_in: OrderCreate, background_tasks: BackgroundTasks):
    """
    Create a new order.

    We fetch product pricing from the inventory service to avoid duplicating
    price logic in the payment service.
    """
    inventory_base_url = os.getenv("INVENTORY_BASE_URL", "http://localhost:8000").rstrip("/")

    try:
        resp = requests.get(
            f"{inventory_base_url}/products/{order_in.id}",
            timeout=float(os.getenv("INVENTORY_REQUEST_TIMEOUT_SECONDS", "3")),
        )
        if resp.status_code == 404:
            raise HTTPException(status_code=404, detail="Product not found")
        resp.raise_for_status()
        product = resp.json()
    except HTTPException:
        raise
    except Exception as exc:
        # Treat inventory errors as upstream failures.
        raise HTTPException(status_code=502, detail="Failed to fetch product") from exc

    price = float(product["price"])
    subtotal = price * int(order_in.quantity)
    fee = 0.2 * subtotal
    total = subtotal + fee

    order = Order(
        product_id=order_in.id,
        price=price,
        fee=fee,
        total=total,
        quantity=int(order_in.quantity),
        status="pending",
    )
    order.save()

    # Complete the order asynchronously and publish an event into Redis Streams.
    background_tasks.add_task(order_completed, order.pk)

    return _serialize_order(order)


def order_completed(order_pk: str):
    """
    Simulate payment completion and publish an 'order completed' event.

    The consumers expect at minimum: pk (order id), product_id, quantity.
    """
    delay = float(os.getenv("ORDER_COMPLETE_DELAY_SECONDS", "5"))
    if delay > 0:
        time.sleep(delay)

    order = Order.get(order_pk)
    order.status = 'completed'
    order.save()
    redis.xadd(
        ORDER_COMPLETED_STREAM,
        {"pk": order.pk, "product_id": order.product_id, "quantity": str(order.quantity)},
        id="*",
    )
