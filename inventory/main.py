import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from redis_om import get_redis_connection, HashModel

try:
    # Optional convenience for local development.
    from dotenv import load_dotenv
except Exception:  # pragma: no cover
    load_dotenv = None

if load_dotenv:
    # Load `inventory/.env` (and optionally project-root `.env` if present).
    load_dotenv(dotenv_path=Path(__file__).with_name(".env"), override=False)
    load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env", override=False)

app = FastAPI(title="Inventory Service")

app.add_middleware(
    CORSMiddleware,
    # Frontend (React) runs on :3000 during local dev.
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


class Product(HashModel):
    name: str
    price: float
    quantity: int

    class Meta:
        database = redis
        # Helps avoid key collisions if multiple services share one Redis.
        model_key_prefix = "inventory"


def _serialize_product(product: Product) -> dict[str, Any]:
    """Stable JSON shape for API responses."""
    return {
        "id": product.pk,
        "name": product.name,
        "price": product.price,
        "quantity": product.quantity,
    }


@app.get("/products")
def list_products():
    return [_serialize_product(Product.get(pk)) for pk in Product.all_pks()]

@app.post("/products")
def create(product: Product):
    # Redis OM HashModel doubles as a request model, but we still keep response
    # shape consistent via serialization.
    product.save()
    return _serialize_product(product)


@app.get("/products/{pk}")
def get(pk: str):
    try:
        return _serialize_product(Product.get(pk))
    except Exception:
        raise HTTPException(status_code=404, detail="Product not found")


@app.delete("/products/{pk}")
def delete(pk: str):
    try:
        Product.get(pk)
    except Exception:
        raise HTTPException(status_code=404, detail="Product not found")

    Product.delete(pk)
    return {"deleted": True, "id": pk}
