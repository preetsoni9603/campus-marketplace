from fastapi import APIRouter, Depends
from database import get_connection
from auth import get_current_user

router = APIRouter()

ITEM_PHOTO = """
    (SELECT file_name FROM product_media
     WHERE product_media.product_id = order_items.product_id AND media_type = 'photo'
     ORDER BY position LIMIT 1) AS cover_photo
"""


@router.get("/orders")
def list_my_orders(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT * FROM orders WHERE buyer_id = %s ORDER BY created_at DESC",
        (user["user_id"],),
    )
    orders = cur.fetchall()

    cur.execute(
        f"""
        SELECT order_items.*, users.email AS seller_email, users.account_type AS seller_type, {ITEM_PHOTO}
        FROM order_items
        JOIN orders ON orders.order_id = order_items.order_id
        JOIN users ON users.user_id = order_items.seller_id
        WHERE orders.buyer_id = %s
        ORDER BY order_items.order_item_id
        """,
        (user["user_id"],),
    )
    items = cur.fetchall()
    cur.close()
    conn.close()

    for order in orders:
        order["items"] = [item for item in items if item["order_id"] == order["order_id"]]

    return orders


@router.get("/sales")
def list_my_sales(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT order_items.*, orders.created_at, orders.pickup_note, orders.status,
            users.email AS buyer_email, {ITEM_PHOTO}
        FROM order_items
        JOIN orders ON orders.order_id = order_items.order_id
        JOIN users ON users.user_id = orders.buyer_id
        WHERE order_items.seller_id = %s
        ORDER BY orders.created_at DESC, order_items.order_item_id
        """,
        (user["user_id"],),
    )
    sales = cur.fetchall()
    cur.close()
    conn.close()

    return sales
