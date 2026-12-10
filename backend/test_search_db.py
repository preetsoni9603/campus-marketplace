import os
import pytest
from fastapi.testclient import TestClient
from main import app
from test_checkout_db import test_database, as_user

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Set TEST_DATABASE_URL to a separate test database to run these tests",
)

PHOTO = [("photos", ("a.png", b"\x89PNG0000", "image/png"))]


def add(client, name, description, category, price):
    response = client.post(
        "/products",
        headers=as_user("seller@slu.edu"),
        data={"name": name, "description": description, "category": category,
              "price": price, "condition": "Fair", "stock_quantity": "1"},
        files=PHOTO,
    )
    assert response.status_code == 201
    return response.json()["product_id"]


def names(response):
    data = response.json()
    items = data["items"] if isinstance(data, dict) else data
    return [item["name"] for item in items]


def test_search_returns_only_items_matching_words_type_and_price():
    client = TestClient(app)
    add(client, "Desk lamp", "LED lamp for studying", "Furniture", "12")
    add(client, "Floor lamp", "Tall lamp, three bulbs", "Furniture", "40")
    add(client, "Lamp timer plug", "Turns a lamp on and off", "Electronics", "8")
    add(client, "Office chair", "Comfortable desk chair", "Furniture", "15")

    response = client.get("/products?q=lamp&category=Furniture&max_price=20", headers=as_user("buyer@slu.edu"))

    assert response.status_code == 200
    assert names(response) == ["Desk lamp"]


def test_search_finds_word_in_description_and_ranks_title_matches_first():
    client = TestClient(app)
    add(client, "Mini fridge", "Small fridge, also fits a microwave on top", "Appliances", "60")
    add(client, "Microwave oven", "700 watt microwave", "Appliances", "35")

    response = client.get("/products?q=microwave", headers=as_user("buyer@slu.edu"))

    assert names(response) == ["Microwave oven", "Mini fridge"]


def test_search_with_min_price_above_max_price_returns_422():
    client = TestClient(app)
    response = client.get("/products?min_price=50&max_price=10", headers=as_user("buyer@slu.edu"))
    assert response.status_code == 422


def test_listing_with_negative_price_is_rejected_and_not_saved():
    client = TestClient(app)
    response = client.post(
        "/products",
        headers=as_user("seller@slu.edu"),
        data={"name": "Desk lamp", "description": "LED lamp", "category": "Furniture",
              "price": "-5", "condition": "Fair", "stock_quantity": "1"},
        files=PHOTO,
    )

    assert response.status_code == 422
    assert client.get("/products/mine", headers=as_user("seller@slu.edu")).json() == []
