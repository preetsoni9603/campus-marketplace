from fastapi.testclient import TestClient
from main import app
from auth import get_current_user

client = TestClient(app)

fake_user = {"user_id": 1, "auth0_id": "test|student", "email": "student@slu.edu"}


def send(body):
    app.dependency_overrides[get_current_user] = lambda: fake_user
    response = client.post("/conversations/1/messages", json={"body": body})
    app.dependency_overrides.clear()
    return response


def test_messages_need_login():
    response = client.get("/conversations/1/messages")
    assert response.status_code == 401


def test_start_chat_needs_login():
    response = client.post("/products/1/conversations")
    assert response.status_code == 401


def test_empty_message_returns_422():
    assert send("   ").status_code == 422


def test_very_long_message_returns_422():
    assert send("a" * 1001).status_code == 422
