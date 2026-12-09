from fastapi import APIRouter, Depends, HTTPException
from database import get_connection
from auth import get_current_user
from products import COVER_PHOTO

router = APIRouter()


@router.post("/products/{product_id}/save")
def save_product(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("SELECT product_id FROM products WHERE product_id = %s AND status = 'active'", (product_id,))
        if cur.fetchone() is None:
            raise HTTPException(status_code=404, detail="This listing does not exist")

        cur.execute(
            "INSERT INTO saved_items (user_id, product_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
            (user["user_id"], product_id),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return {"saved": True}


@router.delete("/products/{product_id}/save")
def unsave_product(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM saved_items WHERE user_id = %s AND product_id = %s",
        (user["user_id"], product_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    return {"saved": False}


@router.get("/saved")
def list_saved(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT products.*, users.email AS seller_email, users.account_type AS seller_type,
            {COVER_PHOTO}, TRUE AS is_saved
        FROM saved_items
        JOIN products ON products.product_id = saved_items.product_id
        JOIN users ON users.user_id = products.seller_id
        WHERE saved_items.user_id = %s AND products.status = 'active'
        ORDER BY saved_items.created_at DESC
        """,
        (user["user_id"],),
    )
    products = cur.fetchall()
    cur.close()
    conn.close()

    return products
