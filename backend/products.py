import re
from fastapi import APIRouter, Depends, HTTPException, Form, File, UploadFile
from pydantic import BaseModel
from database import get_connection
from auth import get_current_user
from recommendations import record_view
from media import check_photo, check_video, save_file, delete_files, PHOTO_TYPES, VIDEO_TYPES, MAX_PHOTOS

router = APIRouter()

CATEGORIES = [
    "Books",
    "Electronics",
    "Appliances",
    "Furniture",
    "Clothing",
    "Kitchen",
    "Dorm & Decor",
    "Sports & Outdoors",
    "Other",
]

CONDITIONS = ["New", "Fair", "Needs repair"]

SELLER_TYPES = {"students": "student", "bookstore": "bookstore"}

MAX_STOCK = 1000

SORT_OPTIONS = {
    "newest": "products.created_at DESC",
    "price_low": "products.price ASC, products.created_at DESC",
    "price_high": "products.price DESC, products.created_at DESC",
    "relevance": "rank DESC, products.created_at DESC",
}

SEARCH_TEXT = "to_tsvector('english', products.name || ' ' || products.description)"

IS_SAVED = """
    EXISTS (SELECT 1 FROM saved_items
            WHERE saved_items.product_id = products.product_id AND saved_items.user_id = %s) AS is_saved
"""

COVER_PHOTO = """
    (SELECT file_name FROM product_media
     WHERE product_media.product_id = products.product_id AND media_type = 'photo'
     ORDER BY position LIMIT 1) AS cover_photo
"""


class ProductUpdate(BaseModel):
    name: str
    description: str
    category: str
    price: float
    condition: str
    stock_quantity: int


def check_details(name, description, category, price, condition, stock_quantity):
    if name.strip() == "":
        raise HTTPException(status_code=422, detail="Name is required")
    if len(name) > 100:
        raise HTTPException(status_code=422, detail="Name must be 100 characters or less")
    if description.strip() == "":
        raise HTTPException(status_code=422, detail="Description is required")
    if category not in CATEGORIES:
        raise HTTPException(status_code=422, detail="Please choose a valid type")
    if condition not in CONDITIONS:
        raise HTTPException(status_code=422, detail="Please choose a valid condition")
    if price < 0:
        raise HTTPException(status_code=422, detail="Price cannot be negative")
    if stock_quantity < 0:
        raise HTTPException(status_code=422, detail="Quantity cannot be negative")
    if stock_quantity > MAX_STOCK:
        raise HTTPException(status_code=422, detail=f"Quantity must be {MAX_STOCK} or less")


@router.post("/products", status_code=201)
def add_product(
    name: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    price: float = Form(...),
    condition: str = Form(...),
    stock_quantity: int = Form(1),
    photos: list[UploadFile] = File(...),
    video: UploadFile | None = File(None),
    user=Depends(get_current_user),
):
    check_details(name, description, category, price, condition, stock_quantity)
    if stock_quantity < 1:
        raise HTTPException(status_code=422, detail="Quantity must be at least 1")

    if len(photos) > MAX_PHOTOS:
        raise HTTPException(status_code=422, detail=f"You can add up to {MAX_PHOTOS} photos")

    photo_data = []
    for photo in photos:
        photo_data.append((check_photo(photo), PHOTO_TYPES[photo.content_type]))

    video_data = None
    if video is not None and video.filename:
        video_data = (check_video(video), VIDEO_TYPES[video.content_type])

    saved_files = []
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            INSERT INTO products (seller_id, name, description, category, price, condition, stock_quantity)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (user["user_id"], name.strip(), description.strip(), category, price, condition, stock_quantity),
        )
        new_product = cur.fetchone()

        for position, (data, extension) in enumerate(photo_data):
            file_name = save_file(data, extension)
            saved_files.append(file_name)
            cur.execute(
                "INSERT INTO product_media (product_id, file_name, media_type, position) VALUES (%s, %s, 'photo', %s)",
                (new_product["product_id"], file_name, position),
            )

        if video_data is not None:
            file_name = save_file(video_data[0], video_data[1])
            saved_files.append(file_name)
            cur.execute(
                "INSERT INTO product_media (product_id, file_name, media_type, position) VALUES (%s, %s, 'video', 0)",
                (new_product["product_id"], file_name),
            )

        conn.commit()
    except Exception:
        conn.rollback()
        delete_files(saved_files)
        raise
    finally:
        cur.close()
        conn.close()

    return new_product


def make_search_query(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return " & ".join(word + ":*" for word in words)


@router.get("/products")
def list_products(
    q: str = "",
    category: str = "",
    condition: str = "",
    seller: str = "",
    min_price: float | None = None,
    max_price: float | None = None,
    sort: str = "",
    user=Depends(get_current_user),
):
    if category and category not in CATEGORIES:
        raise HTTPException(status_code=422, detail="Unknown type")
    if condition and condition not in CONDITIONS:
        raise HTTPException(status_code=422, detail="Unknown condition")
    if seller and seller not in SELLER_TYPES:
        raise HTTPException(status_code=422, detail="Unknown seller type")
    if min_price is not None and min_price < 0:
        raise HTTPException(status_code=422, detail="Minimum price cannot be negative")
    if max_price is not None and max_price < 0:
        raise HTTPException(status_code=422, detail="Maximum price cannot be negative")
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="Minimum price is higher than maximum price")

    search_query = make_search_query(q)

    if sort == "":
        sort = "relevance" if search_query else "newest"
    if sort not in SORT_OPTIONS:
        raise HTTPException(status_code=422, detail="Unknown sort option")
    if sort == "relevance" and not search_query:
        sort = "newest"

    conditions = ["products.status = 'active'", "products.stock_quantity > 0"]
    values = []

    if search_query:
        conditions.append(f"{SEARCH_TEXT} @@ to_tsquery('english', %s)")
        values.append(search_query)
    if category:
        conditions.append("products.category = %s")
        values.append(category)
    if condition:
        conditions.append("products.condition = %s")
        values.append(condition)
    if seller:
        conditions.append("users.account_type = %s")
        values.append(SELLER_TYPES[seller])
    if min_price is not None:
        conditions.append("products.price >= %s")
        values.append(min_price)
    if max_price is not None:
        conditions.append("products.price <= %s")
        values.append(max_price)

    where = "WHERE " + " AND ".join(conditions)

    rank = "0 AS rank"
    rank_values = []
    if search_query:
        rank = f"ts_rank({SEARCH_TEXT}, to_tsquery('english', %s)) AS rank"
        rank_values = [search_query]

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT products.*, users.email AS seller_email, users.account_type AS seller_type,
            {COVER_PHOTO}, {rank}, {IS_SAVED}
        FROM products
        JOIN users ON users.user_id = products.seller_id
        {where}
        ORDER BY {SORT_OPTIONS[sort]}
        """,
        rank_values + [user["user_id"]] + values,
    )
    products = cur.fetchall()
    cur.close()
    conn.close()

    return products


@router.get("/products/mine")
def list_my_products(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT products.*, {COVER_PHOTO},
            (SELECT COUNT(*) FROM conversations
             WHERE conversations.product_id = products.product_id) AS chat_count,
            (SELECT COALESCE(SUM(quantity), 0) FROM order_items
             WHERE order_items.product_id = products.product_id)
            + (SELECT COALESCE(SUM(quantity), 0) FROM sale_records
             WHERE sale_records.product_id = products.product_id) AS sold_count
        FROM products
        WHERE seller_id = %s AND status IN ('active', 'sold')
        ORDER BY status, sold_at DESC NULLS LAST, created_at DESC
        """,
        (user["user_id"],),
    )
    products = cur.fetchall()
    cur.close()
    conn.close()

    return products


def find_active_product(cur, product_id):
    cur.execute("SELECT * FROM products WHERE product_id = %s AND status = 'active'", (product_id,))
    product = cur.fetchone()
    if product is None:
        raise HTTPException(status_code=404, detail="This listing does not exist")
    return product


@router.get("/products/{product_id}")
def get_product(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT products.*, users.email AS seller_email, users.account_type AS seller_type, {IS_SAVED}
        FROM products
        JOIN users ON users.user_id = products.seller_id
        WHERE product_id = %s AND products.status IN ('active', 'sold')
        """,
        (user["user_id"], product_id),
    )
    product = cur.fetchone()

    if product is not None and product["status"] == "sold" and product["seller_id"] != user["user_id"]:
        product = None

    if product is None:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="This listing does not exist")

    cur.execute(
        "SELECT file_name, media_type FROM product_media WHERE product_id = %s ORDER BY media_type, position",
        (product_id,),
    )
    media = cur.fetchall()

    if product["seller_id"] != user["user_id"]:
        record_view(cur, user["user_id"], product_id)
        conn.commit()

    cur.close()
    conn.close()

    product["photos"] = [m["file_name"] for m in media if m["media_type"] == "photo"]
    videos = [m["file_name"] for m in media if m["media_type"] == "video"]
    product["video"] = videos[0] if videos else None
    product["is_mine"] = product["seller_id"] == user["user_id"]

    return product


@router.put("/products/{product_id}")
def update_product(product_id: int, changes: ProductUpdate, user=Depends(get_current_user)):
    check_details(changes.name, changes.description, changes.category, changes.price, changes.condition, changes.stock_quantity)

    conn = get_connection()
    cur = conn.cursor()

    try:
        product = find_active_product(cur, product_id)
        if product["seller_id"] != user["user_id"]:
            raise HTTPException(status_code=403, detail="You can only edit your own listings")

        cur.execute(
            """
            UPDATE products
            SET name = %s, description = %s, category = %s, price = %s, condition = %s, stock_quantity = %s,
                ai_summary = NULL, ai_summary_at = NULL
            WHERE product_id = %s
            RETURNING *
            """,
            (
                changes.name.strip(),
                changes.description.strip(),
                changes.category,
                changes.price,
                changes.condition,
                changes.stock_quantity,
                product_id,
            ),
        )
        updated = cur.fetchone()
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return updated


@router.delete("/products/{product_id}")
def delete_product(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()

    try:
        product = find_active_product(cur, product_id)
        if product["seller_id"] != user["user_id"]:
            raise HTTPException(status_code=403, detail="You can only delete your own listings")

        cur.execute("UPDATE products SET status = 'removed' WHERE product_id = %s", (product_id,))
        cur.execute("DELETE FROM cart_items WHERE product_id = %s", (product_id,))
        cur.execute("DELETE FROM saved_items WHERE product_id = %s", (product_id,))
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return {"deleted": True, "product_id": product_id}


def find_my_product(cur, product_id, user_id, status):
    cur.execute("SELECT * FROM products WHERE product_id = %s AND status = %s", (product_id, status))
    product = cur.fetchone()
    if product is None:
        raise HTTPException(status_code=404, detail="This listing does not exist")
    if product["seller_id"] != user_id:
        raise HTTPException(status_code=403, detail="You can only change your own listings")
    return product


class SoldRequest(BaseModel):
    quantity: int = 1
    sold_to: str


class RelistRequest(BaseModel):
    quantity: int = 1


@router.post("/products/{product_id}/sold")
def mark_as_sold(product_id: int, request: SoldRequest, user=Depends(get_current_user)):
    sold_to = request.sold_to.strip()
    if not sold_to:
        raise HTTPException(status_code=422, detail="Please enter who you sold it to")
    if len(sold_to) > 100:
        raise HTTPException(status_code=422, detail="Buyer name must be 100 characters or less")
    if request.quantity < 1:
        raise HTTPException(status_code=422, detail="Quantity sold must be at least 1")

    conn = get_connection()
    cur = conn.cursor()

    try:
        product = find_my_product(cur, product_id, user["user_id"], "active")
        cur.execute(
            """
            UPDATE products
            SET stock_quantity = stock_quantity - %(q)s,
                status = CASE WHEN stock_quantity = %(q)s THEN 'sold' ELSE status END,
                sold_at = CASE WHEN stock_quantity = %(q)s THEN NOW() ELSE sold_at END
            WHERE product_id = %(id)s AND status = 'active' AND stock_quantity >= %(q)s
            RETURNING *
            """,
            {"q": request.quantity, "id": product_id},
        )
        updated = cur.fetchone()

        if updated is None:
            raise HTTPException(status_code=409, detail=f"Only {product['stock_quantity']} left to sell")

        cur.execute(
            """
            INSERT INTO sale_records (product_id, seller_id, sold_to, quantity, unit_price)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING *
            """,
            (product_id, user["user_id"], sold_to, request.quantity, updated["price"]),
        )
        record = cur.fetchone()

        if updated["status"] == "sold":
            cur.execute("DELETE FROM cart_items WHERE product_id = %s", (product_id,))

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    return {"product": updated, "sale": record}


@router.post("/products/{product_id}/relist")
def relist_product(product_id: int, request: RelistRequest, user=Depends(get_current_user)):
    if request.quantity < 1 or request.quantity > MAX_STOCK:
        raise HTTPException(status_code=422, detail=f"Quantity must be between 1 and {MAX_STOCK}")

    conn = get_connection()
    cur = conn.cursor()

    try:
        find_my_product(cur, product_id, user["user_id"], "sold")
        cur.execute(
            """
            UPDATE products
            SET status = 'active', sold_at = NULL, stock_quantity = %s
            WHERE product_id = %s
            RETURNING *
            """,
            (request.quantity, product_id),
        )
        product = cur.fetchone()
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return product
