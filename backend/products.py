from fastapi import APIRouter, Depends, HTTPException, Form, File, UploadFile
from database import get_connection
from auth import get_current_user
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

COVER_PHOTO = """
    (SELECT file_name FROM product_media
     WHERE product_media.product_id = products.product_id AND media_type = 'photo'
     ORDER BY position LIMIT 1) AS cover_photo
"""


def check_details(name, description, category, price, condition):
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


@router.post("/products", status_code=201)
def add_product(
    name: str = Form(...),
    description: str = Form(...),
    category: str = Form(...),
    price: float = Form(...),
    condition: str = Form(...),
    photos: list[UploadFile] = File(...),
    video: UploadFile | None = File(None),
    user=Depends(get_current_user),
):
    check_details(name, description, category, price, condition)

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
            INSERT INTO products (seller_id, name, description, category, price, condition)
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING *
            """,
            (user["user_id"], name.strip(), description.strip(), category, price, condition),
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


@router.get("/products")
def list_products(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT products.*, users.email AS seller_email, {COVER_PHOTO}
        FROM products
        JOIN users ON users.user_id = products.seller_id
        ORDER BY products.created_at DESC
        """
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
             WHERE conversations.product_id = products.product_id) AS chat_count
        FROM products
        WHERE seller_id = %s
        ORDER BY created_at DESC
        """,
        (user["user_id"],),
    )
    products = cur.fetchall()
    cur.close()
    conn.close()

    return products


@router.get("/products/{product_id}")
def get_product(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT products.*, users.email AS seller_email
        FROM products
        JOIN users ON users.user_id = products.seller_id
        WHERE product_id = %s
        """,
        (product_id,),
    )
    product = cur.fetchone()

    if product is None:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="This listing does not exist")

    cur.execute(
        "SELECT file_name, media_type FROM product_media WHERE product_id = %s ORDER BY media_type, position",
        (product_id,),
    )
    media = cur.fetchall()
    cur.close()
    conn.close()

    product["photos"] = [m["file_name"] for m in media if m["media_type"] == "photo"]
    videos = [m["file_name"] for m in media if m["media_type"] == "video"]
    product["video"] = videos[0] if videos else None
    product["is_mine"] = product["seller_id"] == user["user_id"]

    return product
