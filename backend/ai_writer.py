import base64
import os
import re
import time
import httpx
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from database import get_connection
from auth import get_current_user
from products import CATEGORIES, CONDITIONS
from media import PHOTO_TYPES, MAX_PHOTO_SIZE, UPLOAD_FOLDER

router = APIRouter()

API_URL = "https://api.anthropic.com/v1/messages"
API_VERSION = "2023-06-01"
TIMEOUT_SECONDS = 20
MAX_NAME = 100
MAX_NOTES = 300
MAX_LENGTH = 500
MIN_LENGTH = 40
MAX_SUMMARY = 700
SUMMARY_PHOTOS = 3
MAX_SUMMARY_PHOTO_SIZE = 3_500_000

SYSTEM_PROMPT = (
    "You write short listings for SLU Marketplace, where Saint Louis University students and staff "
    "sell used items to each other. Write 2 to 4 friendly, honest sentences in plain text. "
    "Use only facts from the seller's details and what is clearly visible in the photo. "
    "Never invent brands, sizes, model numbers, accessories or flaws. "
    "State the condition honestly, and if it needs repair, say so plainly. "
    "Do not mention a price, a phone number, an email address, a website or a meeting place. "
    "No headings, lists, emojis or quotation marks. Under 400 characters."
)

SUMMARY_PROMPT = (
    "You help buyers on SLU Marketplace, where Saint Louis University students and staff sell used items. "
    "Look at every photo and read the seller's listing, then write one plain paragraph of 3 to 5 sentences "
    "for a buyer: what the item is, what the photos show about its condition (wear, damage, what is included), "
    "and who it would suit. If the photos show something the listing does not mention, or the photos and the "
    "listing disagree, say so politely. Only describe what you can see or read; never guess brands, sizes or specs. "
    "Do not mention the price, contact details, links or meeting places. No headings, lists, emojis or quotation marks."
)

CONTACT_PATTERN = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.]+"
    r"|https?://\S+|www\.\S+"
    r"|\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}"
    r"|\$\s?\d+"
)

CONDITION_WORDS = {
    "New": "new",
    "Fair": "fair",
    "Needs repair": "repair",
}


def hourly_limit():
    return int(os.getenv("AI_HOURLY_LIMIT", "10"))


def build_prompt(name, category, condition, notes, has_photo):
    lines = [
        f"Item name: {name}",
        f"Type: {category}",
        f"Condition: {condition}",
    ]
    if notes:
        lines.append(f"Seller notes: {notes}")
    if has_photo:
        lines.append("A photo of the item is attached.")
    lines.append("Write the description now.")
    return "\n".join(lines)


def words_from(name):
    return [w for w in re.findall(r"[a-z0-9]+", name.lower()) if len(w) >= 3]


def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def clean_description(text, condition, max_length=MAX_LENGTH):
    text = re.sub(r"[*#_`\"]", "", text)
    text = re.sub(r"\s+", " ", text).strip()

    sentences = [s for s in split_sentences(text) if not CONTACT_PATTERN.search(s)]

    kept = []
    for sentence in sentences:
        if len(" ".join(kept + [sentence])) > max_length:
            break
        kept.append(sentence)
    text = " ".join(kept)

    if condition == "Needs repair" and "repair" not in text.lower():
        text = (text + " It needs some repair.").strip()

    return text


def template_description(name, category, condition, notes):
    opening = {
        "New": f"{name} in new condition.",
        "Fair": f"{name} in fair condition, used but working.",
        "Needs repair": f"{name} that needs some repair, priced for a fixer-upper.",
    }[condition]
    parts = [opening, f"Listed under {category}."]
    if notes:
        parts.append(notes.strip().rstrip(".") + ".")
    parts.append("Message me with any questions or to set up a pickup on campus.")
    return clean_description(" ".join(parts), condition)


def ask_claude(prompt, photo_bytes, photo_type, system=SYSTEM_PROMPT, more_photos=None):
    photos = []
    if photo_bytes:
        photos.append((photo_bytes, photo_type))
    photos = photos + (more_photos or [])

    content = []
    for data, kind in photos:
        content.append({
            "type": "image",
            "source": {"type": "base64", "media_type": kind, "data": base64.b64encode(data).decode()},
        })
    content.append({"type": "text", "text": prompt})

    response = httpx.post(
        API_URL,
        headers={
            "x-api-key": os.getenv("ANTHROPIC_API_KEY", ""),
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        },
        json={
            "model": os.getenv("AI_MODEL", "claude-haiku-5-5"),
            "max_tokens": 300,
            "system": system,
            "messages": [{"role": "user", "content": content}],
        },
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    blocks = response.json().get("content", [])
    return " ".join(block.get("text", "") for block in blocks if block.get("type") == "text")


def write_description(name, category, condition, notes, photo_bytes=None, photo_type=None):
    start = time.perf_counter()
    source = "template"
    reason = "AI is not set up, so a simple description was written."

    if os.getenv("ANTHROPIC_API_KEY"):
        try:
            prompt = build_prompt(name, category, condition, notes, bool(photo_bytes))
            text = clean_description(ask_claude(prompt, photo_bytes, photo_type), condition)
            if len(text) >= MIN_LENGTH:
                source = "ai"
                reason = "Written by AI. Check it before you post."
            else:
                reason = "The AI answer was too short, so a simple description was written."
        except (httpx.HTTPError, ValueError, KeyError):
            reason = "The AI service did not answer, so a simple description was written."

    if source == "template":
        text = template_description(name, category, condition, notes)

    milliseconds = round((time.perf_counter() - start) * 1000)
    return {"description": text, "source": source, "message": reason, "ms": milliseconds}


def check_limit(cur, user_id):
    cur.execute(
        """
        SELECT COUNT(*) AS used FROM ai_requests
        WHERE user_id = %s AND source <> 'summary' AND created_at > NOW() - INTERVAL '1 hour'
        """,
        (user_id,),
    )
    if cur.fetchone()["used"] >= hourly_limit():
        raise HTTPException(status_code=429, detail=f"You can write {hourly_limit()} descriptions an hour. Please try again later.")


@router.post("/ai/describe")
def describe_item(
    name: str = Form(...),
    category: str = Form(...),
    condition: str = Form(...),
    notes: str = Form(""),
    photo: UploadFile | None = File(None),
    user=Depends(get_current_user),
):
    name = name.strip()
    notes = notes.strip()
    if len(name) < 3 or len(name) > MAX_NAME:
        raise HTTPException(status_code=422, detail=f"Item name must be 3 to {MAX_NAME} characters")
    if category not in CATEGORIES:
        raise HTTPException(status_code=422, detail="Please choose a valid type first")
    if condition not in CONDITIONS:
        raise HTTPException(status_code=422, detail="Please choose a condition first")
    if len(notes) > MAX_NOTES:
        raise HTTPException(status_code=422, detail=f"Notes must be {MAX_NOTES} characters or less")

    photo_bytes = None
    photo_type = None
    if photo is not None and photo.filename:
        if photo.content_type not in PHOTO_TYPES:
            raise HTTPException(status_code=422, detail="Photos must be JPG, PNG or WEBP")
        photo_bytes = photo.file.read()
        photo_type = photo.content_type
        if len(photo_bytes) > MAX_PHOTO_SIZE:
            raise HTTPException(status_code=422, detail="Photo is too large (5 MB max)")

    conn = get_connection()
    cur = conn.cursor()
    try:
        check_limit(cur, user["user_id"])
    finally:
        cur.close()
        conn.close()

    result = write_description(name, category, condition, notes, photo_bytes, photo_type)

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO ai_requests (user_id, source, milliseconds) VALUES (%s, %s, %s)",
            (user["user_id"], result["source"], result["ms"]),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return result


EXTENSION_TYPES = {extension: kind for kind, extension in PHOTO_TYPES.items()}


def read_photos(file_names):
    photos = []
    for file_name in file_names[:SUMMARY_PHOTOS]:
        kind = EXTENSION_TYPES.get(os.path.splitext(file_name)[1].lower())
        path = os.path.join(UPLOAD_FOLDER, file_name)
        if kind is None or not os.path.exists(path) or os.path.getsize(path) > MAX_SUMMARY_PHOTO_SIZE:
            continue
        with open(path, "rb") as f:
            photos.append((f.read(), kind))
    return photos


def summary_prompt(product):
    return "\n".join([
        f"Item name: {product['name']}",
        f"Type: {product['category']}",
        f"Condition chosen by the seller: {product['condition']}",
        f"Seller's description: {product['description']}",
        "Write the overview for a buyer now.",
    ])


def write_summary(product, file_names):
    photos = read_photos(file_names)
    text = ask_claude(summary_prompt(product), None, None, system=SUMMARY_PROMPT, more_photos=photos)
    text = clean_description(text, product["condition"], MAX_SUMMARY)
    if len(text) < MIN_LENGTH:
        raise ValueError("The AI answer was too short")
    return text, len(photos)


@router.get("/products/{product_id}/ai-summary")
def product_summary(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            "SELECT * FROM products WHERE product_id = %s AND status IN ('active', 'sold')",
            (product_id,),
        )
        product = cur.fetchone()
        if product is None or (product["status"] == "sold" and product["seller_id"] != user["user_id"]):
            raise HTTPException(status_code=404, detail="This listing does not exist")

        if product["ai_summary"]:
            return {"summary": product["ai_summary"], "source": "saved", "created_at": product["ai_summary_at"]}

        if not os.getenv("ANTHROPIC_API_KEY"):
            return {"summary": None, "source": "off", "created_at": None}

        cur.execute(
            "SELECT file_name FROM product_media WHERE product_id = %s AND media_type = 'photo' ORDER BY position",
            (product_id,),
        )
        file_names = [row["file_name"] for row in cur.fetchall()]
    finally:
        cur.close()
        conn.close()

    start = time.perf_counter()
    try:
        summary, photos_read = write_summary(product, file_names)
    except (httpx.HTTPError, ValueError, KeyError):
        return {"summary": None, "source": "error", "created_at": None}
    milliseconds = round((time.perf_counter() - start) * 1000)

    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            UPDATE products SET ai_summary = %s, ai_summary_at = NOW()
            WHERE product_id = %s AND ai_summary IS NULL
            RETURNING ai_summary_at
            """,
            (summary, product_id),
        )
        saved = cur.fetchone()
        cur.execute(
            "INSERT INTO ai_requests (user_id, source, milliseconds) VALUES (%s, %s, %s)",
            (user["user_id"], "summary", milliseconds),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return {
        "summary": summary,
        "source": "new",
        "photos_read": photos_read,
        "ms": milliseconds,
        "created_at": saved["ai_summary_at"] if saved else None,
    }
