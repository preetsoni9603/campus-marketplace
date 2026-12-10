from fastapi.testclient import TestClient
from main import app
from auth import get_current_user
import products

client = TestClient(app)

fake_user = {"user_id": 1, "auth0_id": "test|student", "email": "student@slu.edu"}

good_item = {
    "name": "Calculus textbook",
    "description": "Used for one semester, no highlights",
    "category": "Books",
    "price": "25",
    "condition": "Fair",
}

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 100


def photo(name="book.png"):
    return ("photos", (name, PNG, "image/png"))


class FakeCursor:
    queries = []

    def execute(self, sql, values=None):
        self.values = values
        FakeCursor.queries.append(sql)

    def fetchone(self):
        return {"product_id": 1, "seller_id": 1, "name": "Calculus textbook"}

    def fetchall(self):
        return []

    def close(self):
        pass


class FakeConnection:
    def cursor(self):
        return FakeCursor()

    def commit(self):
        pass

    def rollback(self):
        pass

    def close(self):
        pass


def add_item(item, files):
    app.dependency_overrides[get_current_user] = lambda: fake_user
    response = client.post("/products", data=item, files=files)
    app.dependency_overrides.clear()
    return response


def test_add_item_without_login_returns_401():
    response = client.post("/products", data=good_item, files=[photo()])
    assert response.status_code == 401


def test_add_good_item_saves_photo(monkeypatch):
    monkeypatch.setattr(products, "get_connection", lambda: FakeConnection())
    FakeCursor.queries = []
    response = add_item(good_item, [photo()])
    assert response.status_code == 201
    assert response.json()["seller_id"] == 1
    assert len([sql for sql in FakeCursor.queries if "INSERT INTO media_files" in sql]) == 1


def test_item_without_photo_returns_422():
    response = add_item(good_item, [])
    assert response.status_code == 422


def test_text_file_as_photo_returns_422():
    response = add_item(good_item, [("photos", ("notes.txt", b"hello", "text/plain"))])
    assert response.status_code == 422


def test_too_many_photos_returns_422():
    response = add_item(good_item, [photo(f"p{i}.png") for i in range(11)])
    assert response.status_code == 422


def test_wrong_video_type_returns_422():
    files = [photo(), ("video", ("clip.avi", b"0000", "video/x-msvideo"))]
    response = add_item(good_item, files)
    assert response.status_code == 422


def test_blank_name_returns_422():
    response = add_item({**good_item, "name": "   "}, [photo()])
    assert response.status_code == 422


def test_negative_price_returns_422():
    response = add_item({**good_item, "price": "-5"}, [photo()])
    assert response.status_code == 422


def test_unknown_type_returns_422():
    response = add_item({**good_item, "category": "Cars"}, [photo()])
    assert response.status_code == 422


def test_unknown_condition_returns_422():
    response = add_item({**good_item, "condition": "Broken"}, [photo()])
    assert response.status_code == 422


def test_list_items_starts_empty(monkeypatch):
    monkeypatch.setattr(products, "get_connection", lambda: FakeConnection())
    app.dependency_overrides[get_current_user] = lambda: fake_user
    response = client.get("/products")
    app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json() == []
