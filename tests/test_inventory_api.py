from fastapi.testclient import TestClient


def test_inventory_crud(inventory_app):
    client = TestClient(inventory_app)

    created = client.post(
        "/products",
        json={"name": "Widget", "price": 10.0, "quantity": 5},
    )
    assert created.status_code == 200
    payload = created.json()
    assert payload["name"] == "Widget"
    assert payload["price"] == 10.0
    assert payload["quantity"] == 5
    assert payload["id"]

    product_id = payload["id"]

    fetched = client.get(f"/products/{product_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == product_id

    listing = client.get("/products")
    assert listing.status_code == 200
    ids = {p["id"] for p in listing.json()}
    assert product_id in ids

    deleted = client.delete(f"/products/{product_id}")
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True

    missing = client.get(f"/products/{product_id}")
    assert missing.status_code == 404

