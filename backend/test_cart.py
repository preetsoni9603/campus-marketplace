from fastapi.testclient import TestClient
from main import app
from auth import get_current_user

client = TestClient(app)

me = {"user_id": 1, "auth0_id": "test|me", "email": "me@slu.edu", "account_type": "student"}


def logged_in(method, path, body=None):
    app.dependency_overrides[get_current_user] = lambda: me
    response = client.request(method, path, json=body)
    app.dependency_overrides.clear()
    return response


def test_cart_needs_login():
    assert client.get("/cart").status_code == 401


def test_checkout_needs_login():
    assert client.post("/checkout", json={}).status_code == 401


def test_orders_need_login():
    assert client.get("/orders").status_code == 401
    assert client.get("/sales").status_code == 401


def test_saved_needs_login():
    assert client.get("/saved").status_code == 401


def test_add_zero_quantity_returns_422():
    assert logged_in("POST", "/cart", {"product_id": 1, "quantity": 0}).status_code == 422


def test_change_to_zero_quantity_returns_422():
    assert logged_in("PATCH", "/cart/1", {"quantity": 0}).status_code == 422


def test_very_long_pickup_note_returns_422():
    assert logged_in("POST", "/checkout", {"pickup_note": "a" * 501}).status_code == 422


def test_unknown_meetup_spot_returns_422():
    assert logged_in("POST", "/checkout", {"meetup_spot": "My dorm room"}).status_code == 422


def test_very_long_meetup_times_returns_422():
    assert logged_in("POST", "/checkout", {"meetup_times": "a" * 201}).status_code == 422
