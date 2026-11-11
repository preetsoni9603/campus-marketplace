from fastapi.testclient import TestClient
from main import app
from auth import get_current_user

client = TestClient(app)

fake_buyer = {"user_id": 1, "auth0_id": "test|buyer", "email": "buyer@test.com", "role": "buyer"}
fake_seller = {"user_id": 2, "auth0_id": "test|seller", "email": "seller@test.com", "role": "seller"}


def test_health_works():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_me_without_token_returns_401():
    response = client.get("/me")
    assert response.status_code == 401


def test_fake_token_returns_401():
    response = client.get("/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert response.status_code == 401


def test_buyer_cannot_use_seller_route():
    app.dependency_overrides[get_current_user] = lambda: fake_buyer
    response = client.get("/seller/test")
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_seller_can_use_seller_route():
    app.dependency_overrides[get_current_user] = lambda: fake_seller
    response = client.get("/seller/test")
    app.dependency_overrides.clear()
    assert response.status_code == 200


def test_seller_cannot_use_buyer_route():
    app.dependency_overrides[get_current_user] = lambda: fake_seller
    response = client.get("/buyer/test")
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_invalid_role_returns_422():
    app.dependency_overrides[get_current_user] = lambda: {**fake_buyer, "role": None}
    response = client.post("/me/role", json={"role": "admin"})
    app.dependency_overrides.clear()
    assert response.status_code == 422
