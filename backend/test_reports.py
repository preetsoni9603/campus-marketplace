from fastapi.testclient import TestClient
from main import app
from auth import get_current_user

client = TestClient(app)

fake_user = {"user_id": 1, "auth0_id": "test|student", "email": "student@slu.edu"}


def send_report(report):
    app.dependency_overrides[get_current_user] = lambda: fake_user
    response = client.post("/reports", json=report)
    app.dependency_overrides.clear()
    return response


def test_report_needs_login():
    response = client.post("/reports", json={"category": "Other", "details": "Something is wrong here"})
    assert response.status_code == 401


def test_unknown_category_returns_422():
    response = send_report({"category": "Spam", "details": "Something is wrong here"})
    assert response.status_code == 422


def test_short_details_returns_422():
    response = send_report({"category": "Other", "details": "bad"})
    assert response.status_code == 422


def test_very_long_details_returns_422():
    response = send_report({"category": "Other", "details": "a" * 2001})
    assert response.status_code == 422


class FakeCursor:
    def execute(self, sql, values=None):
        pass

    def fetchone(self):
        return {"report_id": 7, "product_id": None, "category": "Other", "details": "Something is wrong here", "status": "Open", "created_at": "2026-11-17T10:00:00"}

    def close(self):
        pass


class FakeConnection:
    def cursor(self):
        return FakeCursor()

    def commit(self):
        pass

    def close(self):
        pass


def test_report_is_emailed(monkeypatch):
    import reports

    sent = []
    monkeypatch.setattr(reports, "get_connection", lambda: FakeConnection())
    monkeypatch.setattr(reports, "send_report_email", lambda report, email, listing: sent.append((report["report_id"], email)))

    response = send_report({"category": "Other", "details": "Something is wrong here"})

    assert response.status_code == 201
    assert sent == [(7, "student@slu.edu")]
