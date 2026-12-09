import re
from fastapi import APIRouter, Depends, HTTPException
from database import get_connection
from auth import get_current_user

router = APIRouter()

VIEW_WEIGHT = 1
SAVE_WEIGHT = 3
CART_WEIGHT = 3
MESSAGE_WEIGHT = 4
BUY_WEIGHT = 5
MAX_VIEWS_COUNTED = 3

CATEGORY_SHARE = 0.5
WORDS_SHARE = 0.4
POPULAR_SHARE = 0.1

SEEN_PENALTY = 0.5

MAX_RESULTS = 8
MAX_SIMILAR = 4

STOP_WORDS = {
    "the", "and", "for", "with", "you", "your", "this", "that", "are", "was", "has", "have", "from",
    "used", "new", "good", "great", "like", "condition", "only", "one", "two", "all", "but", "not",
    "very", "can", "will", "few", "some", "near", "pick", "up", "comes", "work", "works",
}

CARD_FIELDS = """
    products.product_id, products.name, products.description, products.category, products.condition,
    products.price, products.stock_quantity, products.status, products.created_at, products.seller_id,
    users.email AS seller_email, users.account_type AS seller_type,
    (SELECT file_name FROM product_media
     WHERE product_media.product_id = products.product_id AND media_type = 'photo'
     ORDER BY position LIMIT 1) AS cover_photo,
    EXISTS (SELECT 1 FROM saved_items
            WHERE saved_items.product_id = products.product_id AND saved_items.user_id = %(me)s) AS is_saved,
    (SELECT COALESCE(SUM(view_count), 0) FROM product_views
     WHERE product_views.product_id = products.product_id)
    + 3 * (SELECT COUNT(*) FROM saved_items WHERE saved_items.product_id = products.product_id)
    + 5 * (SELECT COALESCE(SUM(quantity), 0) FROM order_items WHERE order_items.product_id = products.product_id)
    AS popularity
"""

CANDIDATES_SQL = f"""
    SELECT {CARD_FIELDS}
    FROM products
    JOIN users ON users.user_id = products.seller_id
    WHERE products.status = 'active'
      AND products.stock_quantity > 0
      AND products.seller_id <> %(me)s
      AND products.product_id NOT IN (SELECT product_id FROM cart_items WHERE buyer_id = %(me)s)
      AND products.product_id NOT IN (
          SELECT order_items.product_id FROM order_items
          JOIN orders ON orders.order_id = order_items.order_id
          WHERE orders.buyer_id = %(me)s)
"""

INTEREST_SQL = """
    SELECT products.product_id, products.name, products.description, products.category,
           SUM(interest.weight) AS weight
    FROM (
        SELECT product_id, LEAST(view_count, %(max_views)s) * %(view)s AS weight
        FROM product_views WHERE user_id = %(me)s
        UNION ALL
        SELECT product_id, %(save)s FROM saved_items WHERE user_id = %(me)s
        UNION ALL
        SELECT product_id, %(cart)s FROM cart_items WHERE buyer_id = %(me)s
        UNION ALL
        SELECT product_id, %(message)s FROM conversations WHERE buyer_id = %(me)s
        UNION ALL
        SELECT order_items.product_id, %(buy)s FROM order_items
        JOIN orders ON orders.order_id = order_items.order_id
        WHERE orders.buyer_id = %(me)s
    ) interest
    JOIN products ON products.product_id = interest.product_id
    GROUP BY products.product_id
"""


def words_in(text):
    words = set()
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        if len(word) >= 3 and word not in STOP_WORDS:
            words.add(word)
    return words


def product_words(product):
    return words_in(product["name"] + " " + product["name"] + " " + product["description"])


def word_overlap(words_a, words_b):
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / len(words_a | words_b)


def card(product, score, reason):
    product = dict(product)
    product.pop("popularity", None)
    product.pop("description", None)
    product["score"] = round(score, 3)
    product["reason"] = reason
    return product


def popular_items(candidates, limit):
    ranked = sorted(candidates, key=lambda p: (p["popularity"], p["created_at"]), reverse=True)
    return [card(p, 0, "Popular on SLU Marketplace") for p in ranked[:limit]]


def recommend_for_user(cur, user_id, limit=MAX_RESULTS):
    weights = {
        "me": user_id, "max_views": MAX_VIEWS_COUNTED, "view": VIEW_WEIGHT, "save": SAVE_WEIGHT,
        "cart": CART_WEIGHT, "message": MESSAGE_WEIGHT, "buy": BUY_WEIGHT,
    }
    cur.execute(INTEREST_SQL, weights)
    liked = cur.fetchall()

    cur.execute(CANDIDATES_SQL, {"me": user_id})
    candidates = cur.fetchall()

    if not liked:
        return popular_items(candidates, limit)

    category_weight = {}
    for item in liked:
        category_weight[item["category"]] = category_weight.get(item["category"], 0) + float(item["weight"])
    top_category_weight = max(category_weight.values())

    liked_words = [(item, product_words(item), float(item["weight"])) for item in liked]
    total_weight = sum(weight for _, _, weight in liked_words)
    top_popularity = max([p["popularity"] for p in candidates] + [1])
    seen = {item["product_id"] for item in liked}

    scored = []
    for product in candidates:
        words = product_words(product)
        category_score = category_weight.get(product["category"], 0) / top_category_weight

        words_score = 0.0
        best_match = None
        best_overlap = 0.0
        for item, item_words, weight in liked_words:
            overlap = word_overlap(words, item_words)
            words_score = words_score + overlap * weight / total_weight
            if overlap > best_overlap and item["product_id"] != product["product_id"]:
                best_overlap = overlap
                best_match = item

        popular_score = product["popularity"] / top_popularity
        score = CATEGORY_SHARE * category_score + WORDS_SHARE * min(words_score * 3, 1) + POPULAR_SHARE * popular_score
        if product["product_id"] in seen:
            score = score * SEEN_PENALTY

        if best_match is not None:
            reason = f"Similar to {best_match['name']}"
        elif category_score > 0:
            reason = f"Because you looked at {product['category']}"
        else:
            reason = "Popular on SLU Marketplace"
        scored.append((score, product, reason))

    scored.sort(key=lambda row: (row[0], row[1]["created_at"]), reverse=True)
    return [card(product, score, reason) for score, product, reason in scored[:limit]]


def similar_to(cur, product, user_id, limit=MAX_SIMILAR):
    cur.execute(CANDIDATES_SQL + " AND products.product_id <> %(product)s",
                {"me": user_id, "product": product["product_id"]})
    candidates = cur.fetchall()

    words = product_words(product)
    price = float(product["price"])
    scored = []
    for other in candidates:
        same_category = 1.0 if other["category"] == product["category"] else 0.0
        overlap = word_overlap(words, product_words(other))
        other_price = float(other["price"])
        top_price = max(price, other_price, 1)
        price_score = 1 - abs(price - other_price) / top_price
        score = 0.5 * same_category + 0.4 * min(overlap * 3, 1) + 0.1 * price_score
        if same_category or overlap > 0:
            scored.append((score, other))

    scored.sort(key=lambda row: (row[0], row[1]["created_at"]), reverse=True)
    return [card(other, score, "") for score, other in scored[:limit]]


def record_view(cur, user_id, product_id):
    cur.execute(
        """
        INSERT INTO product_views (user_id, product_id)
        VALUES (%s, %s)
        ON CONFLICT (user_id, product_id)
        DO UPDATE SET view_count = product_views.view_count + 1, last_viewed_at = NOW()
        """,
        (user_id, product_id),
    )


@router.get("/recommendations")
def get_recommendations(user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    items = recommend_for_user(cur, user["user_id"])
    cur.close()
    conn.close()

    return items


@router.get("/products/{product_id}/similar")
def get_similar(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products WHERE product_id = %s AND status <> 'removed'", (product_id,))
    product = cur.fetchone()

    if product is None:
        cur.close()
        conn.close()
        raise HTTPException(status_code=404, detail="This listing does not exist")

    items = similar_to(cur, product, user["user_id"])
    cur.close()
    conn.close()

    return items
