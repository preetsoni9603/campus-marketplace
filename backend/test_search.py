from fastapi.testclient import TestClient
from main import app
from auth import get_current_user
from products import make_search_query
import products

client = TestClient(app)

fake_user = {"user_id": 1, "auth0_id": "test|student", "email": "student@slu.edu"}


class FakeCursor:
    def __init__(self, log):
        self.log = log

    def execute(self, sql, values=None):
        self.log.append((sql, values))

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def __init__(self, log):
        self.log = log

    def cursor(self):
        return FakeCursor(self.log)

    def close(self):
        pass


def search(monkeypatch, params):
    log = []
    monkeypatch.setattr(products, "get_connection", lambda: FakeConnection(log))
    app.dependency_overrides[get_current_user] = lambda: fake_user
    response = client.get("/products", params=params)
    app.dependency_overrides.clear()
    return response, log


def test_search_words_become_prefix_query():
    assert make_search_query("Mini Fridge") == "mini:* & fridge:*"
    assert make_search_query("calc!!") == "calc:*"
    assert make_search_query("   ") == ""


def test_search_ignores_special_characters():
    assert make_search_query("lamp'; DROP TABLE products;--") == "lamp:* & drop:* & table:* & products:*"


def test_search_needs_login():
    assert client.get("/products", params={"q": "lamp"}).status_code == 401


def test_keyword_and_filters_are_sent_to_database(monkeypatch):
    response, log = search(monkeypatch, {"q": "desk lamp", "category": "Furniture", "condition": "New", "min_price": 5, "max_price": 20})
    assert response.status_code == 200
    sql, values = log[0]
    assert "to_tsquery" in sql
    assert "ORDER BY rank DESC" in sql
    assert values == ["desk:* & lamp:*", 1, "desk:* & lamp:*", "Furniture", "New", 5.0, 20.0]
    assert "products.stock_quantity > 0" in sql


def test_no_keyword_sorts_by_newest(monkeypatch):
    response, log = search(monkeypatch, {})
    assert response.status_code == 200
    assert "ORDER BY products.created_at DESC" in log[0][0]


def test_sort_by_price(monkeypatch):
    response, log = search(monkeypatch, {"sort": "price_low"})
    assert "ORDER BY products.price ASC" in log[0][0]


def test_unknown_type_returns_422(monkeypatch):
    response, log = search(monkeypatch, {"category": "Cars"})
    assert response.status_code == 422


def test_unknown_sort_returns_422(monkeypatch):
    response, log = search(monkeypatch, {"sort": "random"})
    assert response.status_code == 422


def test_min_higher_than_max_returns_422(monkeypatch):
    response, log = search(monkeypatch, {"min_price": 50, "max_price": 10})
    assert response.status_code == 422


def test_negative_price_returns_422(monkeypatch):
    response, log = search(monkeypatch, {"min_price": -1})
    assert response.status_code == 422


def test_filter_by_bookstore(monkeypatch):
    response, log = search(monkeypatch, {"seller": "bookstore"})
    assert response.status_code == 200
    sql, values = log[0]
    assert "users.account_type = %s" in sql
    assert "bookstore" in values


def test_unknown_seller_type_returns_422(monkeypatch):
    response, log = search(monkeypatch, {"seller": "teachers"})
    assert response.status_code == 422
