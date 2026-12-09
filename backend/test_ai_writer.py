import httpx
import ai_writer
from ai_writer import build_prompt, clean_description, template_description, write_description


def test_prompt_has_the_sellers_details():
    prompt = build_prompt("Desk lamp", "Furniture", "Fair", "LED, USB port", True)
    assert "Item name: Desk lamp" in prompt
    assert "Condition: Fair" in prompt
    assert "Seller notes: LED, USB port" in prompt
    assert "photo" in prompt


def test_clean_removes_contact_details_prices_and_markdown():
    text = "**Great lamp** for your desk. Call me at 314-555-1234. Only $20! Works well."
    cleaned = clean_description(text, "Fair")
    assert cleaned == "Great lamp for your desk. Works well."


def test_clean_removes_emails_and_links():
    text = "Nice chair. Email me at sam@slu.edu or see www.example.com today. Sturdy and clean."
    assert clean_description(text, "New") == "Nice chair. Sturdy and clean."


def test_clean_keeps_it_short():
    text = " ".join(["This sentence is about the item and nothing else."] * 30)
    assert len(clean_description(text, "New")) <= ai_writer.MAX_LENGTH


def test_clean_always_mentions_repair():
    assert "repair" in clean_description("A rolling chair with a tall back.", "Needs repair")


def test_template_uses_the_details():
    text = template_description("Mini fridge", "Appliances", "Fair", "Pick up near Grand Hall")
    assert text.startswith("Mini fridge in fair condition")
    assert "Grand Hall" in text


def test_without_a_key_the_template_is_used(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    result = write_description("Desk lamp", "Furniture", "New", "")
    assert result["source"] == "template"
    assert result["description"].startswith("Desk lamp in new condition")


def test_ai_answer_is_cleaned(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_writer, "ask_claude", lambda prompt, photo, kind: "A bright **LED desk lamp** with three light levels. Text 314-555-0000.")
    result = write_description("Desk lamp", "Furniture", "New", "")
    assert result["source"] == "ai"
    assert result["description"] == "A bright LED desk lamp with three light levels."


def test_ai_error_falls_back_to_template(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    def broken(prompt, photo, kind):
        raise httpx.ConnectTimeout("timed out")

    monkeypatch.setattr(ai_writer, "ask_claude", broken)
    result = write_description("Desk lamp", "Furniture", "New", "")
    assert result["source"] == "template"
    assert "did not answer" in result["message"]


def test_request_sent_to_claude(monkeypatch):
    sent = {}

    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            return {"content": [{"type": "text", "text": "Clean lamp."}]}

    def fake_post(url, headers, json, timeout):
        sent.update(url=url, headers=headers, body=json)
        return Reply()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_writer.httpx, "post", fake_post)
    assert ai_writer.ask_claude("hi", b"abc", "image/png") == "Clean lamp."
    assert sent["headers"]["x-api-key"] == "test-key"
    assert sent["body"]["messages"][0]["content"][0]["type"] == "image"
    assert sent["body"]["system"] == ai_writer.SYSTEM_PROMPT


def test_summary_prompt_has_the_listing():
    product = {"name": "Road bike", "category": "Sports & Outdoors", "condition": "Fair", "description": "New tires."}
    prompt = ai_writer.summary_prompt(product)
    assert "Item name: Road bike" in prompt
    assert "Seller's description: New tires." in prompt


def test_read_photos_skips_missing_and_wrong_files(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_writer, "UPLOAD_FOLDER", str(tmp_path))
    (tmp_path / "a.png").write_bytes(b"png")
    (tmp_path / "b.mp4").write_bytes(b"video")
    photos = ai_writer.read_photos(["a.png", "b.mp4", "missing.jpg"])
    assert photos == [(b"png", "image/png")]


def test_summary_sends_every_photo(monkeypatch):
    sent = {}

    def fake(prompt, photo, kind, system, more_photos):
        sent.update(system=system, photos=more_photos)
        return "A road bike with a medium frame. The photos show clean tires and a small scratch on the frame."

    monkeypatch.setattr(ai_writer, "ask_claude", fake)
    monkeypatch.setattr(ai_writer, "read_photos", lambda names: [(b"1", "image/png"), (b"2", "image/jpeg")])
    product = {"name": "Road bike", "category": "Sports & Outdoors", "condition": "Fair", "description": "New tires."}
    text, count = ai_writer.write_summary(product, ["1.png", "2.jpg"])
    assert count == 2
    assert len(sent["photos"]) == 2
    assert sent["system"] == ai_writer.SUMMARY_PROMPT
    assert "scratch" in text
