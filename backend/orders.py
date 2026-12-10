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
        """
        SELECT orders.*, payments.card_brand, payments.card_last4, payments.reference
        FROM orders
        LEFT JOIN payments ON payments.order_id = orders.order_id
        WHERE orders.buyer_id = %s
        ORDER BY orders.created_at DESC
        """,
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
        SELECT 'online' AS sale_type, 'o' || order_items.order_item_id AS sale_key,
            order_items.product_id, order_items.product_name, order_items.quantity, order_items.unit_price,
            orders.created_at AS sold_at, users.email AS sold_to, orders.order_id,
            orders.pickup_note, orders.meetup_spot, orders.meetup_times, orders.payment_method, {ITEM_PHOTO}
        FROM order_items
        JOIN orders ON orders.order_id = order_items.order_id
        JOIN users ON users.user_id = orders.buyer_id
        WHERE order_items.seller_id = %(me)s

        UNION ALL

        SELECT 'in_person' AS sale_type, 'r' || sale_records.sale_record_id AS sale_key,
            sale_records.product_id, products.name, sale_records.quantity, sale_records.unit_price,
            sale_records.created_at, sale_records.sold_to, NULL,
            '', '', '', 'in_person',
            (SELECT file_name FROM product_media
             WHERE product_media.product_id = sale_records.product_id AND media_type = 'photo'
             ORDER BY position LIMIT 1)
        FROM sale_records
        JOIN products ON products.product_id = sale_records.product_id
        WHERE sale_records.seller_id = %(me)s

        ORDER BY sold_at DESC
        """,
        {"me": user["user_id"]},
    )
    sales = cur.fetchall()
    cur.close()
    conn.close()

    return sales
