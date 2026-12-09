import os
import httpx
import pytest
from fastapi.testclient import TestClient
from main import app
from test_checkout_db import test_database, as_user

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_DATABASE_URL"),
    reason="Set TEST_DATABASE_URL to a separate test database to run these tests",
)


def test_ai_describe_works_without_key_and_has_a_limit(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("AI_HOURLY_LIMIT", "2")
    client = TestClient(app)
    seller = as_user("writer@slu.edu")
    details = {"name": "Desk lamp", "category": "Furniture", "condition": "New"}

    first = client.post("/ai/describe", headers=seller, data=details)
    assert first.status_code == 200
    assert first.json()["source"] == "template"
    assert client.post("/ai/describe", headers=seller, data=details).status_code == 200
    assert client.post("/ai/describe", headers=seller, data=details).status_code == 429


def test_ai_describe_checks_input():
    client = TestClient(app)
    seller = as_user("writer@slu.edu")
    assert client.post("/ai/describe", headers=seller, data={"name": "x", "category": "Furniture", "condition": "New"}).status_code == 422
    assert client.post("/ai/describe", headers=seller, data={"name": "Lamp", "category": "Cars", "condition": "New"}).status_code == 422


def post_listing(client, email):
    response = client.post(
        "/products",
        headers=as_user(email),
        data={"name": "Road bike", "description": "Medium frame, new tires.", "category": "Sports & Outdoors",
              "price": "120", "condition": "Fair", "stock_quantity": "1"},
        files=[("photos", ("a.png", b"\x89PNG0000", "image/png"))],
    )
    return response.json()["product_id"]


def test_summary_is_off_without_a_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    client = TestClient(app)
    product_id = post_listing(client, "seller@slu.edu")

    result = client.get(f"/products/{product_id}/ai-summary", headers=as_user("buyer@slu.edu")).json()
    assert result["source"] == "off"
    assert result["summary"] is None


def test_summary_is_made_once_saved_and_cleared_after_edit(monkeypatch):
    import ai_writer
    calls = []

    def fake(prompt, photo, kind, system, more_photos):
        calls.append(len(more_photos))
        return "A medium road bike. The photo shows the frame and tires in good shape. Good for getting around campus."

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_writer, "ask_claude", fake)
    client = TestClient(app)
    product_id = post_listing(client, "seller@slu.edu")
    buyer = as_user("buyer@slu.edu")

    first = client.get(f"/products/{product_id}/ai-summary", headers=buyer).json()
    assert first["source"] == "new"
    assert first["photos_read"] == 1
    second = client.get(f"/products/{product_id}/ai-summary", headers=buyer).json()
    assert second["source"] == "saved"
    assert second["summary"] == first["summary"]
    assert len(calls) == 1

    client.put(f"/products/{product_id}", headers=as_user("seller@slu.edu"), json={
        "name": "Road bike", "description": "Medium frame, new tires, includes lock.", "category": "Sports & Outdoors",
        "price": 110, "condition": "Fair", "stock_quantity": 1,
    })
    assert client.get(f"/products/{product_id}/ai-summary", headers=buyer).json()["source"] == "new"
    assert len(calls) == 2


def test_summary_error_does_not_break_the_page(monkeypatch):
    import ai_writer

    def broken(prompt, photo, kind, system, more_photos):
        raise httpx.ReadTimeout("slow")

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_writer, "ask_claude", broken)
    client = TestClient(app)
    product_id = post_listing(client, "seller@slu.edu")

    response = client.get(f"/products/{product_id}/ai-summary", headers=as_user("buyer@slu.edu"))
    assert response.status_code == 200
    assert response.json()["source"] == "error"
    assert client.get("/products/999999/ai-summary", headers=as_user("buyer@slu.edu")).status_code == 404
