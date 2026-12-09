import os
import pytest
from fastapi.testclient import TestClient
from main import app
from test_checkout_db import test_database, as_user

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Set TEST_DATABASE_URL to a separate test database to run these tests",
)


def post(client, email, name, description, category, price="20"):
    response = client.post(
        "/products",
        headers=as_user(email),
        data={"name": name, "description": description, "category": category,
              "price": price, "condition": "Fair", "stock_quantity": "1"},
        files=[("photos", ("a.png", b"\x89PNG0000", "image/png"))],
    )
    assert response.status_code == 201
    return response.json()["product_id"]


def make_listings(client):
    return {
        "calculus": post(client, "alice@slu.edu", "Calculus textbook", "Stewart calculus 8th edition", "Books", "45"),
        "physics": post(client, "alice@slu.edu", "Physics textbook", "University physics textbook volume 1", "Books", "50"),
        "chem": post(client, "bob@slu.edu", "Chemistry lab manual", "General chemistry lab book", "Books", "15"),
        "lamp": post(client, "bob@slu.edu", "Desk lamp", "LED desk lamp with USB port", "Furniture", "15"),
        "fridge": post(client, "carol@slu.edu", "Mini fridge", "Dorm fridge 3 cubic feet", "Appliances", "60"),
        "bike": post(client, "carol@slu.edu", "Road bike", "Medium frame road bike", "Sports & Outdoors", "120"),
    }


def ids(items):
    return [item["product_id"] for item in items]


def test_new_user_gets_popular_items():
    client = TestClient(app)
    items = make_listings(client)
    client.post(f"/products/{items['bike']}/save", headers=as_user("fan@slu.edu"))

    result = client.get("/recommendations", headers=as_user("new@slu.edu")).json()
    assert result[0]["product_id"] == items["bike"]
    assert result[0]["reason"] == "Popular on SLU Marketplace"


def test_viewing_a_textbook_recommends_other_textbooks():
    client = TestClient(app)
    items = make_listings(client)
    buyer = as_user("buyer@slu.edu")

    client.get(f"/products/{items['calculus']}", headers=buyer)
    client.get(f"/products/{items['calculus']}", headers=buyer)

    result = client.get("/recommendations", headers=buyer).json()
    assert set(ids(result[:2])) == {items["physics"], items["chem"]}
    assert result[0]["reason"] == "Similar to Calculus textbook"


def test_recommendations_skip_own_cart_and_bought_items():
    client = TestClient(app)
    items = make_listings(client)
    alice = as_user("alice@slu.edu")

    client.get(f"/products/{items['chem']}", headers=alice)
    client.post("/cart", headers=alice, json={"product_id": items["lamp"]})
    result = ids(client.get("/recommendations", headers=alice).json())

    assert items["calculus"] not in result
    assert items["physics"] not in result
    assert items["lamp"] not in result


def test_sold_items_are_never_recommended():
    client = TestClient(app)
    items = make_listings(client)
    client.post(f"/products/{items['physics']}/sold", headers=as_user("alice@slu.edu"), json={"sold_to": "Sam"})
    buyer = as_user("buyer@slu.edu")
    client.get(f"/products/{items['calculus']}", headers=buyer)

    assert items["physics"] not in ids(client.get("/recommendations", headers=buyer).json())


def test_similar_items_match_category_and_words():
    client = TestClient(app)
    items = make_listings(client)

    similar = ids(client.get(f"/products/{items['calculus']}/similar", headers=as_user("buyer@slu.edu")).json())
    assert similar[0] == items["physics"]
    assert set(similar) == {items["physics"], items["chem"]}


def test_seller_views_are_not_counted():
    client = TestClient(app)
    items = make_listings(client)
    client.get(f"/products/{items['bike']}", headers=as_user("carol@slu.edu"))

    result = client.get("/recommendations", headers=as_user("new@slu.edu")).json()
    assert all(item["reason"] == "Popular on SLU Marketplace" for item in result)
    assert result[0]["product_id"] == items["bike"]

