from fastapi.testclient import TestClient


class _DummyResponse:
    def __init__(self, *, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError("http error")


def test_create_order_computes_totals_and_completes(payment_app, monkeypatch):
    def fake_get(url, timeout):
        # Payment service expects `price` from inventory.
        return _DummyResponse(status_code=200, payload={"id": "p1", "price": 10.0})

    monkeypatch.setattr("payment.main.requests.get", fake_get)

    client = TestClient(payment_app)

    created = client.post("/orders", json={"id": "p1", "quantity": 2})
    assert created.status_code == 200
    order = created.json()
    assert order["status"] == "pending"
    assert order["price"] == 10.0
    assert order["quantity"] == 2
    assert order["fee"] == 4.0
    assert order["total"] == 24.0

    order_id = order["id"]
    fetched = client.get(f"/orders/{order_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "completed"

