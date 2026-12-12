from fastapi.testclient import TestClient
from main import app
import auth
from auth import get_current_user, verify_token, is_slu_email, is_allowed_email, EMAIL_CLAIM

client = TestClient(app)

fake_user = {"user_id": 1, "auth0_id": "test|student", "email": "student@slu.edu"}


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


def test_logged_in_student_can_see_profile():
    app.dependency_overrides[get_current_user] = lambda: fake_user
    response = client.get("/me")
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["email"] == "student@slu.edu"


def test_gmail_account_is_blocked():
    app.dependency_overrides[verify_token] = lambda: {"sub": "test|outsider", EMAIL_CLAIM: "someone@gmail.com"}
    response = client.get("/me")
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_token_without_email_is_blocked():
    app.dependency_overrides[verify_token] = lambda: {"sub": "test|no-email"}
    response = client.get("/me")
    app.dependency_overrides.clear()
    assert response.status_code == 403


def test_slu_email_check():
    assert is_slu_email("student@slu.edu")
    assert is_slu_email("Student@SLU.EDU")
    assert not is_slu_email("student@gmail.com")
    assert not is_slu_email("student@notslu.edu")
    assert not is_slu_email("student@slu.edu.fake.com")
    assert not is_slu_email(None)


def test_allowed_email_list(monkeypatch):
    monkeypatch.setattr(auth, "ALLOWED_EMAILS", ["guest@gmail.com"])
    assert is_allowed_email("student@slu.edu")
    assert is_allowed_email("Guest@Gmail.com")
    assert not is_allowed_email("other@gmail.com")
    assert not is_allowed_email(None)


def test_bookstore_email_is_allowed(monkeypatch):
    monkeypatch.setattr(auth, "BOOKSTORE_EMAILS", ["store@example.com"])
    assert is_allowed_email("store@example.com")
