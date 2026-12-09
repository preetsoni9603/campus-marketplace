import os
import sys
from database import get_connection, setup_database
from media import UPLOAD_FOLDER, save_file, delete_files
from demo_data import ITEMS, BOOKSTORE_ITEMS, SELLERS, CONDITIONS, make_photo

DEMO_EMAIL = "demo.%@slu.edu"


def remove_demo_data(cur):
    cur.execute(
        """
        SELECT file_name FROM product_media
        JOIN products ON products.product_id = product_media.product_id
        JOIN users ON users.user_id = products.seller_id
        WHERE users.email LIKE %s
        """,
        (DEMO_EMAIL,),
    )
    files = [row["file_name"] for row in cur.fetchall()]
    cur.execute(
        """
        DELETE FROM orders WHERE order_id IN (
            SELECT order_items.order_id FROM order_items
            JOIN users ON users.user_id = order_items.seller_id
            WHERE users.email LIKE %s)
        """,
        (DEMO_EMAIL,),
    )
    cur.execute("DELETE FROM users WHERE email LIKE %s", (DEMO_EMAIL,))
    return files


def add_user(cur, name, account_type):
    email = f"demo.{name}@slu.edu"
    cur.execute(
        """
        INSERT INTO users (auth0_id, email, account_type)
        VALUES (%s, %s, %s)
        RETURNING user_id
        """,
        ("demo|" + name, email, account_type),
    )
    return cur.fetchone()["user_id"]


def add_listing(cur, seller_id, name, description, category, price, condition, stock):
    cur.execute(
        """
        INSERT INTO products (seller_id, name, description, category, price, condition, stock_quantity)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING product_id
        """,
        (seller_id, name, description, category, price, condition, stock),
    )
    product_id = cur.fetchone()["product_id"]
    file_name = save_file(make_photo(category), ".png")
    cur.execute(
        "INSERT INTO product_media (product_id, file_name, media_type, position) VALUES (%s, %s, 'photo', 0)",
        (product_id, file_name),
    )
    return product_id


def main():
    setup_database()
    conn = get_connection()
    cur = conn.cursor()

    old_files = remove_demo_data(cur)

    if "--remove" in sys.argv:
        conn.commit()
        delete_files(old_files)
        print("Removed all demo users and their listings.")
        return

    sellers = [add_user(cur, name, "student") for name in SELLERS]
    bookstore = add_user(cur, "bookstore", "bookstore")

    product_ids = []
    for number, (name, description, category, price, topic) in enumerate(ITEMS):
        seller = sellers[number % len(sellers)]
        condition = CONDITIONS[number % len(CONDITIONS)]
        product_ids.append(add_listing(cur, seller, name, description, category, price, condition, 1))

    for name, description, category, price, stock, topic in BOOKSTORE_ITEMS:
        product_ids.append(add_listing(cur, bookstore, name, description, category, price, "New", stock))

    for number, product_id in enumerate(product_ids):
        viewer = sellers[(number + 1) % len(sellers)]
        cur.execute(
            "INSERT INTO product_views (user_id, product_id, view_count) VALUES (%s, %s, %s)",
            (viewer, product_id, 1 + number % 4),
        )
        if number % 3 == 0:
            cur.execute("INSERT INTO saved_items (user_id, product_id) VALUES (%s, %s)", (viewer, product_id))

    conn.commit()
    cur.close()
    conn.close()
    delete_files(old_files)
    print(f"Added {len(product_ids)} demo listings from {len(sellers)} students and the SLU Bookstore.")
    print(f"Photos saved in {UPLOAD_FOLDER}")
    print("Run 'python seed_demo.py --remove' to delete them.")


if __name__ == "__main__":
    main()
