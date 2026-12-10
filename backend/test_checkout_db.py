import os
import threading
import pytest
from fastapi import Depends
from fastapi.security import HTTPBearer
from fastapi.testclient import TestClient

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not TEST_DATABASE_URL,
    reason="Set TEST_DATABASE_URL to a separate test database to run these tests",
)

from main import app
from auth import verify_token, EMAIL_CLAIM
from database import get_connection, setup_database

bearer = HTTPBearer(auto_error=False)


def token_is_email(credentials=Depends(bearer)):
    email = credentials.credentials
    return {"sub": "test|" + email, EMAIL_CLAIM: email}


@pytest.fixture(autouse=True)
def test_database(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", TEST_DATABASE_URL)
    setup_database()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("TRUNCATE users, products RESTART IDENTITY CASCADE")
    conn.commit()
    cur.close()
    conn.close()
    app.dependency_overrides[verify_token] = token_is_email
    yield
    app.dependency_overrides.clear()


def as_user(email):
    return {"Authorization": "Bearer " + email}


def post_item(client, email, stock):
    response = client.post(
        "/products",
        headers=as_user(email),
        data={"name": "Mini fridge", "description": "Dorm fridge", "category": "Appliances",
              "price": "60", "condition": "New", "stock_quantity": str(stock)},
        files=[("photos", ("a.png", b"\x89PNG0000", "image/png"))],
    )
    assert response.status_code == 201
    return response.json()["product_id"]


def stock_of(client, product_id):
    return client.get(f"/products/{product_id}", headers=as_user("seller@slu.edu")).json()["stock_quantity"]


def test_checkout_saves_order_and_lowers_stock_once():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 3)

    assert client.post("/cart", headers=as_user("buyer@slu.edu"), json={"product_id": product_id, "quantity": 2}).status_code == 201
    response = client.post("/checkout", headers=as_user("buyer@slu.edu"), json={"pickup_note": "Library lobby"})

    assert response.status_code == 201
    assert float(response.json()["total_amount"]) == 120.0
    assert stock_of(client, product_id) == 1
    assert client.get("/cart", headers=as_user("buyer@slu.edu")).json()["items"] == []
    orders = client.get("/orders", headers=as_user("buyer@slu.edu")).json()
    assert len(orders) == 1 and orders[0]["items"][0]["quantity"] == 2
    sales = client.get("/sales", headers=as_user("seller@slu.edu")).json()
    assert sales[0]["sold_to"] == "buyer@slu.edu"
    assert sales[0]["sale_type"] == "online"


def test_two_buyers_last_item_only_one_wins():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 1)

    for buyer in ["a@slu.edu", "b@slu.edu"]:
        assert client.post("/cart", headers=as_user(buyer), json={"product_id": product_id}).status_code == 201

    results = []

    def buy(buyer):
        results.append(TestClient(app).post("/checkout", headers=as_user(buyer), json={}).status_code)

    threads = [threading.Thread(target=buy, args=(b,)) for b in ["a@slu.edu", "b@slu.edu"]]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(results) == [201, 409]
    assert stock_of(client, product_id) == 0


def test_buyer_cannot_edit_sellers_listing():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 2)

    response = client.put(
        f"/products/{product_id}",
        headers=as_user("buyer@slu.edu"),
        json={"name": "Hacked", "description": "x", "category": "Other", "price": 0, "condition": "New", "stock_quantity": 0},
    )

    assert response.status_code == 403
    assert client.get(f"/products/{product_id}", headers=as_user("buyer@slu.edu")).json()["name"] == "Mini fridge"


def test_seller_cannot_buy_own_item():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 2)
    response = client.post("/cart", headers=as_user("seller@slu.edu"), json={"product_id": product_id})
    assert response.status_code == 400


def test_cannot_add_more_than_stock():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 2)
    response = client.post("/cart", headers=as_user("buyer@slu.edu"), json={"product_id": product_id, "quantity": 3})
    assert response.status_code == 409


def test_deleted_listing_disappears_and_leaves_cart():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 2)
    client.post("/cart", headers=as_user("buyer@slu.edu"), json={"product_id": product_id})

    assert client.delete(f"/products/{product_id}", headers=as_user("seller@slu.edu")).status_code == 200
    assert client.get(f"/products/{product_id}", headers=as_user("buyer@slu.edu")).status_code == 404
    assert client.get("/cart", headers=as_user("buyer@slu.edu")).json()["items"] == []


def test_save_and_unsave():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 1)

    assert client.post(f"/products/{product_id}/save", headers=as_user("buyer@slu.edu")).status_code == 200
    assert len(client.get("/saved", headers=as_user("buyer@slu.edu")).json()) == 1
    client.delete(f"/products/{product_id}/save", headers=as_user("buyer@slu.edu"))
    assert client.get("/saved", headers=as_user("buyer@slu.edu")).json() == []


def test_bookstore_account(monkeypatch):
    import auth
    monkeypatch.setattr(auth, "BOOKSTORE_EMAILS", ["bookstore@slu.edu"])
    client = TestClient(app)
    assert client.get("/me", headers=as_user("bookstore@slu.edu")).json()["account_type"] == "bookstore"
    post_item(client, "bookstore@slu.edu", 50)
    post_item(client, "student@slu.edu", 1)
    shop = client.get("/products", headers=as_user("buyer@slu.edu"), params={"seller": "bookstore"}).json()
    assert len(shop) == 1 and shop[0]["seller_type"] == "bookstore"



def test_mark_as_sold_hides_listing_from_buyers():
    client = TestClient(app)
    seller = as_user("seller@slu.edu")
    buyer = as_user("buyer@slu.edu")
    product_id = post_item(client, "seller@slu.edu", 2)
    client.post("/cart", headers=buyer, json={"product_id": product_id})

    assert client.post(f"/products/{product_id}/sold", headers=seller, json={"quantity": 2, "sold_to": "Sam"}).status_code == 200
    mine = client.get("/products/mine", headers=seller).json()
    assert [p["status"] for p in mine] == ["sold"]
    assert client.get(f"/products/{product_id}", headers=seller).status_code == 200

    assert client.get(f"/products/{product_id}", headers=buyer).status_code == 404
    assert client.get("/products", headers=buyer).json() == []
    assert client.get("/cart", headers=buyer).json()["items"] == []
    assert client.post(f"/products/{product_id}/conversations", headers=buyer).status_code == 400

    assert client.post(f"/products/{product_id}/relist", headers=seller, json={"quantity": 3}).status_code == 200
    assert stock_of(client, product_id) == 3
    assert client.get(f"/products/{product_id}", headers=buyer).status_code == 200


def test_only_owner_can_mark_as_sold():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 1)

    response = client.post(f"/products/{product_id}/sold", headers=as_user("other@slu.edu"), json={"sold_to": "Sam"})
    assert response.status_code == 403


def test_inbox_shows_chats_and_unread_count():
    client = TestClient(app)
    seller = as_user("seller@slu.edu")
    buyer = as_user("buyer@slu.edu")
    product_id = post_item(client, "seller@slu.edu", 1)

    conversation_id = client.post(f"/products/{product_id}/conversations", headers=buyer).json()["conversation_id"]
    assert client.get("/conversations", headers=seller).json() == []
    client.post(f"/conversations/{conversation_id}/messages", headers=buyer, json={"body": "Is this available?"})
    assert client.get("/conversations/unread", headers=buyer).json()["unread"] == 0

    inbox = client.get("/conversations", headers=seller).json()
    assert len(inbox) == 1
    assert inbox[0]["role"] == "selling"
    assert inbox[0]["other_email"] == "buyer@slu.edu"
    assert inbox[0]["last_message"] == "Is this available?"
    assert client.get("/conversations/unread", headers=seller).json()["unread"] == 1

    client.get(f"/conversations/{conversation_id}/messages", headers=seller)
    assert client.get("/conversations/unread", headers=seller).json()["unread"] == 0
    assert client.get("/conversations", headers=buyer).json()[0]["role"] == "buying"


TEST_VISA = {"name_on_card": "Test Buyer", "number": "4242 4242 4242 4242", "expiry": "12/30", "cvc": "123"}


def test_mark_some_sold_keeps_rest_for_sale():
    client = TestClient(app)
    seller = as_user("seller@slu.edu")
    product_id = post_item(client, "seller@slu.edu", 5)

    response = client.post(f"/products/{product_id}/sold", headers=seller, json={"quantity": 1, "sold_to": "Maya"})
    assert response.status_code == 200
    assert response.json()["product"]["stock_quantity"] == 4
    assert response.json()["product"]["status"] == "active"

    product = client.get(f"/products/{product_id}", headers=as_user("buyer@slu.edu")).json()
    assert product["stock_quantity"] == 4

    mine = client.get("/products/mine", headers=seller).json()[0]
    assert mine["sold_count"] == 1

    sales = client.get("/sales", headers=seller).json()
    assert sales[0]["sale_type"] == "in_person"
    assert sales[0]["sold_to"] == "Maya"
    assert sales[0]["quantity"] == 1


def test_cannot_mark_more_sold_than_in_stock():
    client = TestClient(app)
    seller = as_user("seller@slu.edu")
    product_id = post_item(client, "seller@slu.edu", 2)

    assert client.post(f"/products/{product_id}/sold", headers=seller, json={"quantity": 3, "sold_to": "Maya"}).status_code == 409
    assert client.post(f"/products/{product_id}/sold", headers=seller, json={"quantity": 0, "sold_to": "Maya"}).status_code == 422
    assert client.post(f"/products/{product_id}/sold", headers=seller, json={"quantity": 1, "sold_to": "  "}).status_code == 422
    assert stock_of(client, product_id) == 2


def test_selling_last_unit_online_marks_item_sold():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 1)
    client.post("/cart", headers=as_user("buyer@slu.edu"), json={"product_id": product_id})
    client.post("/checkout", headers=as_user("buyer@slu.edu"), json={})

    mine = client.get("/products/mine", headers=as_user("seller@slu.edu")).json()[0]
    assert mine["status"] == "sold"
    assert client.get(f"/products/{product_id}", headers=as_user("buyer@slu.edu")).status_code == 404


def test_card_payment_saves_receipt_without_full_card_number():
    client = TestClient(app)
    buyer = as_user("buyer@slu.edu")
    product_id = post_item(client, "seller@slu.edu", 2)
    client.post("/cart", headers=buyer, json={"product_id": product_id})

    response = client.post("/checkout", headers=buyer, json={"payment_method": "card", "card": TEST_VISA})
    assert response.status_code == 201
    order = response.json()
    assert order["status"] == "Paid"
    assert order["payment"]["card_brand"] == "Visa"
    assert order["payment"]["card_last4"] == "4242"
    assert order["payment"]["reference"].startswith("PAY-")

    saved = client.get("/orders", headers=buyer).json()[0]
    assert saved["card_last4"] == "4242"
    assert "4242424242424242" not in str(saved)


def test_declined_card_does_not_change_stock_or_cart():
    client = TestClient(app)
    buyer = as_user("buyer@slu.edu")
    product_id = post_item(client, "seller@slu.edu", 2)
    client.post("/cart", headers=buyer, json={"product_id": product_id})

    declined = dict(TEST_VISA, number="4000 0000 0000 0002")
    response = client.post("/checkout", headers=buyer, json={"payment_method": "card", "card": declined})
    assert response.status_code == 402
    assert stock_of(client, product_id) == 2
    assert len(client.get("/cart", headers=buyer).json()["items"]) == 1
    assert client.get("/orders", headers=buyer).json() == []


def test_meetup_spot_and_times_are_saved_for_buyer_and_seller():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 2)

    client.post("/cart", headers=as_user("buyer@slu.edu"), json={"product_id": product_id})
    response = client.post(
        "/checkout",
        headers=as_user("buyer@slu.edu"),
        json={"meetup_spot": "Busch Student Center", "meetup_times": "Mon or Wed after 3pm"},
    )

    assert response.status_code == 201
    assert response.json()["meetup_spot"] == "Busch Student Center"
    order = client.get("/orders", headers=as_user("buyer@slu.edu")).json()[0]
    assert order["meetup_spot"] == "Busch Student Center"
    assert order["meetup_times"] == "Mon or Wed after 3pm"
    sale = client.get("/sales", headers=as_user("seller@slu.edu")).json()[0]
    assert sale["meetup_spot"] == "Busch Student Center"
    assert sale["meetup_times"] == "Mon or Wed after 3pm"


def test_uploaded_photo_is_stored_in_database_and_served():
    client = TestClient(app)
    product_id = post_item(client, "seller@slu.edu", 1)
    file_name = client.get(f"/products/{product_id}", headers=as_user("buyer@slu.edu")).json()["photos"][0]

    response = client.get(f"/uploads/{file_name}")

    assert response.status_code == 200
    assert response.headers["content-type"] == "image/png"
    assert response.content == b"\x89PNG0000"
    assert client.get("/uploads/missing.png").status_code == 404
