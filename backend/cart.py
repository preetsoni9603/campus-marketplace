from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_connection
from auth import get_current_user
from products import COVER_PHOTO
from payments import CardDetails, charge_test_card

router = APIRouter()

MAX_PICKUP_NOTE = 500
MAX_MEETUP_TIMES = 200
MEETUP_SPOTS = ["Pius Library main gate", "Busch Student Center", "Wool Center"]


class CartAdd(BaseModel):
    product_id: int
    quantity: int = 1


class CartChange(BaseModel):
    quantity: int


class CheckoutRequest(BaseModel):
    pickup_note: str = ""
    meetup_spot: str = ""
    meetup_times: str = ""
    payment_method: str = "cash"
    card: CardDetails | None = None


def check_quantity(quantity):
    if quantity < 1:
        raise HTTPException(status_code=422, detail="Quantity must be at least 1")


@router.get("/cart")
def get_cart(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT cart_items.product_id, cart_items.quantity,
            products.name, products.price, products.stock_quantity, products.status,
            products.category, products.condition,
            users.email AS seller_email, users.account_type AS seller_type, {COVER_PHOTO}
        FROM cart_items
        JOIN products ON products.product_id = cart_items.product_id
        JOIN users ON users.user_id = products.seller_id
        WHERE cart_items.buyer_id = %s
        ORDER BY cart_items.added_at
        """,
        (user["user_id"],),
    )
    items = cur.fetchall()
    cur.close()
    conn.close()

    total = 0
    for item in items:
        item["available"] = item["status"] == "active" and item["stock_quantity"] >= item["quantity"]
        item["line_total"] = float(item["price"]) * item["quantity"]
        if item["available"]:
            total += item["line_total"]

    return {"items": items, "total": round(total, 2), "count": sum(i["quantity"] for i in items)}


@router.post("/cart", status_code=201)
def add_to_cart(request: CartAdd, user=Depends(get_current_user)):
    check_quantity(request.quantity)

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            "SELECT * FROM products WHERE product_id = %s AND status = 'active'",
            (request.product_id,),
        )
        product = cur.fetchone()
        if product is None:
            raise HTTPException(status_code=404, detail="This listing does not exist")
        if product["seller_id"] == user["user_id"]:
            raise HTTPException(status_code=400, detail="You cannot buy your own listing")

        cur.execute(
            "SELECT quantity FROM cart_items WHERE buyer_id = %s AND product_id = %s",
            (user["user_id"], request.product_id),
        )
        existing = cur.fetchone()
        new_quantity = request.quantity + (existing["quantity"] if existing else 0)

        if new_quantity > product["stock_quantity"]:
            raise HTTPException(status_code=409, detail=f"Only {product['stock_quantity']} left in stock")

        cur.execute(
            """
            INSERT INTO cart_items (buyer_id, product_id, quantity)
            VALUES (%s, %s, %s)
            ON CONFLICT (buyer_id, product_id) DO UPDATE SET quantity = EXCLUDED.quantity
            """,
            (user["user_id"], request.product_id, new_quantity),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return {"product_id": request.product_id, "quantity": new_quantity}


@router.patch("/cart/{product_id}")
def change_cart_quantity(product_id: int, request: CartChange, user=Depends(get_current_user)):
    check_quantity(request.quantity)

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT products.stock_quantity
            FROM cart_items
            JOIN products ON products.product_id = cart_items.product_id
            WHERE cart_items.buyer_id = %s AND cart_items.product_id = %s
            """,
            (user["user_id"], product_id),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="This item is not in your cart")
        if request.quantity > row["stock_quantity"]:
            raise HTTPException(status_code=409, detail=f"Only {row['stock_quantity']} left in stock")

        cur.execute(
            "UPDATE cart_items SET quantity = %s WHERE buyer_id = %s AND product_id = %s",
            (request.quantity, user["user_id"], product_id),
        )
        conn.commit()
    finally:
        cur.close()
        conn.close()

    return {"product_id": product_id, "quantity": request.quantity}


@router.delete("/cart/{product_id}")
def remove_from_cart(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM cart_items WHERE buyer_id = %s AND product_id = %s",
        (user["user_id"], product_id),
    )
    conn.commit()
    cur.close()
    conn.close()

    return {"removed": True}


@router.post("/checkout", status_code=201)
def checkout(request: CheckoutRequest, user=Depends(get_current_user)):
    pickup_note = request.pickup_note.strip()
    if len(pickup_note) > MAX_PICKUP_NOTE:
        raise HTTPException(status_code=422, detail=f"Pickup note must be {MAX_PICKUP_NOTE} characters or less")
    meetup_spot = request.meetup_spot.strip()
    meetup_times = request.meetup_times.strip()
    if meetup_spot and meetup_spot not in MEETUP_SPOTS:
        raise HTTPException(status_code=422, detail="Please pick one of the meetup spots")
    if len(meetup_times) > MAX_MEETUP_TIMES:
        raise HTTPException(status_code=422, detail=f"Meetup times must be {MAX_MEETUP_TIMES} characters or less")
    if request.payment_method not in ("cash", "card"):
        raise HTTPException(status_code=422, detail="Payment method must be cash or card")
    if request.payment_method == "card" and request.card is None:
        raise HTTPException(status_code=422, detail="Please enter your card details")

    payment = None
    if request.payment_method == "card":
        payment = charge_test_card(request.card)

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT cart_items.product_id, cart_items.quantity, products.name
            FROM cart_items
            JOIN products ON products.product_id = cart_items.product_id
            WHERE cart_items.buyer_id = %s
            ORDER BY cart_items.product_id
            """,
            (user["user_id"],),
        )
        cart_items = cur.fetchall()

        if not cart_items:
            raise HTTPException(status_code=400, detail="Your cart is empty")

        bought = []
        for item in cart_items:
            cur.execute(
                """
                UPDATE products
                SET stock_quantity = stock_quantity - %(q)s,
                    status = CASE WHEN stock_quantity = %(q)s THEN 'sold' ELSE status END,
                    sold_at = CASE WHEN stock_quantity = %(q)s THEN NOW() ELSE sold_at END
                WHERE product_id = %(id)s AND status = 'active' AND stock_quantity >= %(q)s
                RETURNING product_id, name, price, seller_id
                """,
                {"q": item["quantity"], "id": item["product_id"]},
            )
            product = cur.fetchone()

            if product is None:
                conn.rollback()
                raise HTTPException(
                    status_code=409,
                    detail=f"Sorry, \"{item['name']}\" is sold out or doesn't have enough left. Please update your cart.",
                )
            if product["seller_id"] == user["user_id"]:
                conn.rollback()
                raise HTTPException(status_code=400, detail="You cannot buy your own listing")

            bought.append((product, item["quantity"]))

        total = sum(float(product["price"]) * quantity for product, quantity in bought)

        cur.execute(
            """
            INSERT INTO orders (buyer_id, total_amount, pickup_note, meetup_spot, meetup_times, payment_method, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING order_id, total_amount, pickup_note, meetup_spot, meetup_times, payment_method, status, created_at
            """,
            (user["user_id"], total, pickup_note, meetup_spot, meetup_times, request.payment_method,
             "Paid" if payment else "Pay at pickup"),
        )
        order = cur.fetchone()

        order["payment"] = None
        if payment:
            cur.execute(
                """
                INSERT INTO payments (order_id, amount, card_brand, card_last4, reference)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING card_brand, card_last4, reference, status, created_at
                """,
                (order["order_id"], total, payment["card_brand"], payment["card_last4"], payment["reference"]),
            )
            order["payment"] = cur.fetchone()

        for product, quantity in bought:
            cur.execute(
                """
                INSERT INTO order_items (order_id, product_id, seller_id, product_name, quantity, unit_price)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (order["order_id"], product["product_id"], product["seller_id"], product["name"], quantity, product["price"]),
            )

        cur.execute("DELETE FROM cart_items WHERE buyer_id = %s", (user["user_id"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()

    return order
