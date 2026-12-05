from fastapi.testclient import TestClient
from main import app
from auth import get_current_user
import products

client = TestClient(app)

me = {"user_id": 1, "auth0_id": "test|me", "email": "me@slu.edu", "account_type": "student"}

good_changes = {
    "name": "Desk lamp",
    "description": "LED lamp",
    "category": "Furniture",
    "price": 15,
    "condition": "New",
    "stock_quantity": 2,
}


class FakeCursor:
    def __init__(self, product):
        self.product = product

    def execute(self, sql, values=None):
        self.sql = sql

    def fetchone(self):
        return self.product

    def close(self):
        pass


class FakeConnection:
    def __init__(self, product):
        self.product = product
        self.committed = False

    def cursor(self):
        return FakeCursor(self.product)

    def commit(self):
        self.committed = True

    def close(self):
        pass


def use_database(monkeypatch, product):
    conn = FakeConnection(product)
    monkeypatch.setattr(products, "get_connection", lambda: conn)
    app.dependency_overrides[get_current_user] = lambda: me
    return conn


def finish():
    app.dependency_overrides.clear()


def test_edit_someone_elses_listing_returns_403(monkeypatch):
    conn = use_database(monkeypatch, {"product_id": 5, "seller_id": 2})
    response = client.put("/products/5", json=good_changes)
    finish()
    assert response.status_code == 403
    assert conn.committed is False


def test_edit_missing_listing_returns_404(monkeypatch):
    use_database(monkeypatch, None)
    response = client.put("/products/99", json=good_changes)
    finish()
    assert response.status_code == 404


def test_edit_own_listing_works(monkeypatch):
    conn = use_database(monkeypatch, {"product_id": 5, "seller_id": 1})
    response = client.put("/products/5", json=good_changes)
    finish()
    assert response.status_code == 200
    assert conn.committed is True


def test_edit_with_negative_stock_returns_422(monkeypatch):
    use_database(monkeypatch, {"product_id": 5, "seller_id": 1})
    response = client.put("/products/5", json={**good_changes, "stock_quantity": -1})
    finish()
    assert response.status_code == 422


def test_edit_with_negative_price_returns_422(monkeypatch):
    use_database(monkeypatch, {"product_id": 5, "seller_id": 1})
    response = client.put("/products/5", json={**good_changes, "price": -3})
    finish()
    assert response.status_code == 422


def test_delete_someone_elses_listing_returns_403(monkeypatch):
    conn = use_database(monkeypatch, {"product_id": 5, "seller_id": 2})
    response = client.delete("/products/5")
    finish()
    assert response.status_code == 403
    assert conn.committed is False


def test_delete_own_listing_works(monkeypatch):
    conn = use_database(monkeypatch, {"product_id": 5, "seller_id": 1})
    response = client.delete("/products/5")
    finish()
    assert response.status_code == 200
    assert conn.committed is True


def test_add_item_with_zero_stock_returns_422():
    app.dependency_overrides[get_current_user] = lambda: me
    response = client.post(
        "/products",
        data={**{k: str(v) for k, v in good_changes.items()}, "stock_quantity": "0"},
        files=[("photos", ("a.png", b"\x89PNG0000", "image/png"))],
    )
    finish()
    assert response.status_code == 422


def test_add_item_with_huge_stock_returns_422():
    app.dependency_overrides[get_current_user] = lambda: me
    response = client.post(
        "/products",
        data={**{k: str(v) for k, v in good_changes.items()}, "stock_quantity": "5000"},
        files=[("photos", ("a.png", b"\x89PNG0000", "image/png"))],
    )
    finish()
    assert response.status_code == 422
