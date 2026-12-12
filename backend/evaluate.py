import os
import random
import statistics
import sys
import threading
import time
from datetime import datetime

EVAL_DATABASE_URL = os.getenv("EVAL_DATABASE_URL")
if not EVAL_DATABASE_URL:
    print("Set EVAL_DATABASE_URL to an empty database just for this script. All its data is deleted.")
    sys.exit(1)
os.environ["DATABASE_URL"] = EVAL_DATABASE_URL

from fastapi import Depends
from fastapi.security import HTTPBearer
from fastapi.testclient import TestClient
from main import app
from auth import verify_token, EMAIL_CLAIM
from database import get_connection, setup_database
from demo_data import many_listings

SEARCH_QUERIES = {
    "textbook": "textbook",
    "calculator": "calculator",
    "laptop": "laptop",
    "headphones": "headphones",
    "desk": "desk",
    "lamp": "lamp",
    "fridge": "fridge",
    "microwave": "microwave",
    "coffee": "coffee",
    "bike": "bike",
    "dumbbells": "fitness",
    "jacket": "clothing",
}

QUALITY_LISTINGS = 144
SPEED_LISTINGS = 3000
SPEED_USERS = 20
BUYERS = 20
STOCK = 5

bearer = HTTPBearer(auto_error=False)


def token_is_email(credentials=Depends(bearer)):
    return {"sub": "eval|" + credentials.credentials, EMAIL_CLAIM: credentials.credentials}


def as_user(email):
    return {"Authorization": "Bearer " + email}


def reset_database():
    setup_database()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("TRUNCATE users, products RESTART IDENTITY CASCADE")
    conn.commit()
    cur.close()
    conn.close()


def add_listings(listings):
    conn = get_connection()
    cur = conn.cursor()
    topics = {}
    for listing in listings:
        email = f"{listing['seller']}@slu.edu"
        cur.execute(
            """
            INSERT INTO users (auth0_id, email) VALUES (%s, %s)
            ON CONFLICT (auth0_id) DO UPDATE SET email = EXCLUDED.email
            RETURNING user_id
            """,
            ("eval|" + email, email),
        )
        seller_id = cur.fetchone()["user_id"]
        cur.execute(
            """
            INSERT INTO products (seller_id, name, description, category, price, condition, stock_quantity)
            VALUES (%s, %s, %s, %s, %s, %s, 1)
            RETURNING product_id
            """,
            (seller_id, listing["name"], listing["description"], listing["category"],
             listing["price"], listing["condition"]),
        )
        topics[cur.fetchone()["product_id"]] = listing["topic"]
    conn.commit()
    cur.close()
    conn.close()
    return topics


def precision(result_ids, relevant, k):
    top = result_ids[:k]
    if not top:
        return 0.0
    return sum(1 for product_id in top if product_id in relevant) / k


def ids(response):
    return [item["product_id"] for item in response.json()]


def check_search(client, topics):
    rows = []
    for query, topic in SEARCH_QUERIES.items():
        relevant = {pid for pid, t in topics.items() if t == topic}
        result = ids(client.get(f"/products?q={query}", headers=as_user("searcher@slu.edu")))
        rows.append((query, topic, precision(result, relevant, 5)))
    return rows


def check_recommendations(client, topics):
    picker = random.Random(3)
    all_ids = list(topics)
    for number in range(10):
        browser = as_user(f"browser{number}@slu.edu")
        for product_id in picker.sample(all_ids, 6):
            client.get(f"/products/{product_id}", headers=browser)

    popular_list = ids(client.get("/recommendations", headers=as_user("newcomer@slu.edu")))

    rows = []
    for topic in sorted(set(topics.values())):
        items = [pid for pid, t in topics.items() if t == topic]
        viewed, saved = items[0], items[1]
        user = as_user(f"fan.{topic}@slu.edu")
        client.get(f"/products/{viewed}", headers=user)
        client.get(f"/products/{viewed}", headers=user)
        client.post(f"/products/{saved}/save", headers=user)

        relevant = set(items) - {viewed, saved}
        personal = precision(ids(client.get("/recommendations", headers=user)), relevant, 5)
        popular = precision(popular_list, relevant, 5)
        similar = precision(ids(client.get(f"/products/{viewed}/similar", headers=user)), set(items) - {viewed}, 4)
        rows.append((topic, personal, popular, similar))
    return rows


def timed(client, path, email):
    start = time.perf_counter()
    response = client.get(path, headers=as_user(email))
    assert response.status_code == 200, response.text
    return (time.perf_counter() - start) * 1000


def summary(times):
    ordered = sorted(times)
    p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
    return statistics.median(ordered), p95, ordered[-1]


def check_speed(client):
    topics = add_listings(many_listings(SPEED_LISTINGS, seed=11))
    picker = random.Random(5)
    all_ids = list(topics)
    for number in range(SPEED_USERS):
        for product_id in picker.sample(all_ids, 8):
            client.get(f"/products/{product_id}", headers=as_user(f"speed{number}@slu.edu"))

    total = len(all_ids) + QUALITY_LISTINGS
    for query in SEARCH_QUERIES:
        timed(client, f"/products?q={query}", "speed0@slu.edu")
    search_times = [timed(client, f"/products?q={query}", "speed0@slu.edu")
                    for _ in range(20) for query in SEARCH_QUERIES]
    browse_times = [timed(client, "/products", "speed0@slu.edu") for _ in range(20)]
    rec_times = [timed(client, "/recommendations", f"speed{n}@slu.edu") for n in range(SPEED_USERS)]
    similar_times = [timed(client, f"/products/{pid}/similar", "speed1@slu.edu") for pid in picker.sample(all_ids, 20)]
    return total, [
        ("Search (`GET /products?q=...`)", search_times),
        ("Browse all (`GET /products`)", browse_times),
        ("Recommended for you (`GET /recommendations`)", rec_times),
        ("Similar items (`GET /products/{id}/similar`)", similar_times),
    ]


def check_overselling(rounds=5):
    rows = []
    for round_number in range(1, rounds + 1):
        client = TestClient(app)
        response = client.post(
            "/products",
            headers=as_user("race.seller@slu.edu"),
            data={"name": "Last few concert tickets", "description": "Race test item", "category": "Other",
                  "price": "10", "condition": "New", "stock_quantity": str(STOCK)},
            files=[("photos", ("a.png", b"\x89PNG0000", "image/png"))],
        )
        product_id = response.json()["product_id"]
        buyers = [f"race{round_number}.{n}@slu.edu" for n in range(BUYERS)]
        for buyer in buyers:
            client.post("/cart", headers=as_user(buyer), json={"product_id": product_id})

        start_together = threading.Barrier(BUYERS)
        codes = []

        def buy(buyer):
            own_client = TestClient(app)
            start_together.wait()
            codes.append(own_client.post("/checkout", headers=as_user(buyer), json={}).status_code)

        threads = [threading.Thread(target=buy, args=(buyer,)) for buyer in buyers]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        product = client.get(f"/products/{product_id}", headers=as_user("race.seller@slu.edu")).json()
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT COALESCE(SUM(quantity), 0) AS sold FROM order_items WHERE product_id = %s", (product_id,))
        sold = cur.fetchone()["sold"]
        cur.close()
        conn.close()
        rows.append((round_number, codes.count(201), codes.count(409), product["stock_quantity"], sold, product["status"]))
    return rows


def main():
    app.dependency_overrides[verify_token] = token_is_email
    reset_database()
    client = TestClient(app)

    topics = add_listings(many_listings(QUALITY_LISTINGS))
    search_rows = check_search(client, topics)
    rec_rows = check_recommendations(client, topics)
    total, speed_rows = check_speed(client)
    race_rows = check_overselling()

    lines = [
        "# SLU Marketplace evaluation results",
        "",
        f"Run on {datetime.now():%Y-%m-%d %H:%M} with `python evaluate.py`.",
        "",
        "## 1. Search quality (Precision@5)",
        "",
        f"{QUALITY_LISTINGS} labeled listings, at least 8 per topic. A result counts as relevant when its topic matches the query.",
        "",
        "| Query | Relevant topic | Precision@5 |",
        "|---|---|---|",
    ]
    lines += [f"| {q} | {t} | {p:.2f} |" for q, t, p in search_rows]
    lines += [f"| **Average** | | **{statistics.mean(p for _, _, p in search_rows):.2f}** |", ""]

    lines += [
        "## 2. Recommendation quality",
        "",
        "For each topic, a new user views one item twice and saves a second item from that topic. "
        "Relevant items are the other listings of the same topic. "
        "*Popular only* is the baseline a brand new user gets. *Similar items* is measured on the item page, which shows 4 items.",
        "",
        "| Topic | Recommended for you P@5 | Popular only P@5 | Similar items P@4 |",
        "|---|---|---|---|",
    ]
    lines += [f"| {t} | {a:.2f} | {b:.2f} | {c:.2f} |" for t, a, b, c in rec_rows]
    lines += [
        f"| **Average** | **{statistics.mean(r[1] for r in rec_rows):.2f}** | "
        f"**{statistics.mean(r[2] for r in rec_rows):.2f}** | **{statistics.mean(r[3] for r in rec_rows):.2f}** |",
        "",
        "## 3. Speed",
        "",
        f"{total} listings and {SPEED_USERS} users with view history. Times include the API and the database, measured in-process. Each search query runs once to warm up, then 20 times.",
        "",
        "| Request | Calls | Median (ms) | 95th percentile (ms) | Slowest (ms) |",
        "|---|---|---|---|---|",
    ]
    for name, times in speed_rows:
        median, p95, slowest = summary(times)
        lines.append(f"| {name} | {len(times)} | {median:.1f} | {p95:.1f} | {slowest:.1f} |")

    lines += [
        "",
        "## 4. Overselling",
        "",
        f"An item with {STOCK} in stock. {BUYERS} buyers each have 1 in their cart and press checkout at the same moment.",
        "",
        "| Round | Orders placed | Turned away (409) | Stock left | Units sold | Status |",
        "|---|---|---|---|---|---|",
    ]
    lines += [f"| {r} | {ok} | {no} | {left} | {sold} | {status} |" for r, ok, no, left, sold, status in race_rows]
    never_oversold = all(ok == STOCK and left == 0 and sold == STOCK for _, ok, _, left, sold, _ in race_rows)
    if never_oversold:
        result = f"stock never went below 0 and exactly {STOCK} units were sold every round."
    else:
        result = "**overselling found, check the checkout code.**"
    lines += ["", "Result: " + result, ""]

    lines += [
        "## Notes",
        "",
        "- The labeled listings are generated from `demo_data.py`, so each topic uses clear words. Real listings are messier, so real scores would be lower.",
        "- *Popular only* is the same list for everyone, so it rarely matches one person's interest. This is why the personal recommendations matter.",
        "- `GET /products` returns every matching listing with no paging, so browsing all 3000+ listings is the slowest call. Paging would be the next improvement.",
    ]

    output = os.path.join(os.path.dirname(__file__), "evaluation_results.md")
    with open(output, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nSaved to {output}")


if __name__ == "__main__":
    main()
