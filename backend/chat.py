from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from database import get_connection
from auth import get_current_user

router = APIRouter()


class MessageRequest(BaseModel):
    body: str


def find_product(cur, product_id):
    cur.execute("SELECT product_id, seller_id FROM products WHERE product_id = %s", (product_id,))
    product = cur.fetchone()
    if product is None:
        raise HTTPException(status_code=404, detail="This listing does not exist")
    return product


def find_conversation_for_user(cur, conversation_id, user_id):
    cur.execute(
        """
        SELECT conversations.*, products.seller_id
        FROM conversations
        JOIN products ON products.product_id = conversations.product_id
        WHERE conversation_id = %s
        """,
        (conversation_id,),
    )
    conversation = cur.fetchone()
    if conversation is None:
        raise HTTPException(status_code=404, detail="This chat does not exist")
    if user_id not in (conversation["buyer_id"], conversation["seller_id"]):
        raise HTTPException(status_code=403, detail="You are not part of this chat")
    return conversation


@router.get("/products/{product_id}/conversations")
def list_product_conversations(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()

    try:
        product = find_product(cur, product_id)

        sql = """
            SELECT conversations.conversation_id, users.email AS buyer_email,
                (SELECT body FROM messages
                 WHERE messages.conversation_id = conversations.conversation_id
                 ORDER BY created_at DESC LIMIT 1) AS last_message,
                (SELECT MAX(created_at) FROM messages
                 WHERE messages.conversation_id = conversations.conversation_id) AS last_message_at
            FROM conversations
            JOIN users ON users.user_id = conversations.buyer_id
            WHERE conversations.product_id = %s
        """

        if product["seller_id"] == user["user_id"]:
            cur.execute(sql + " ORDER BY last_message_at DESC NULLS LAST", (product_id,))
        else:
            cur.execute(sql + " AND conversations.buyer_id = %s", (product_id, user["user_id"]))

        conversations = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    return conversations


@router.post("/products/{product_id}/conversations")
def start_conversation(product_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()

    try:
        product = find_product(cur, product_id)

        if product["seller_id"] == user["user_id"]:
            raise HTTPException(status_code=400, detail="You cannot message yourself about your own listing")

        cur.execute(
            "SELECT * FROM conversations WHERE product_id = %s AND buyer_id = %s",
            (product_id, user["user_id"]),
        )
        conversation = cur.fetchone()

        if conversation is None:
            cur.execute(
                "INSERT INTO conversations (product_id, buyer_id) VALUES (%s, %s) RETURNING *",
                (product_id, user["user_id"]),
            )
            conversation = cur.fetchone()
            conn.commit()
    finally:
        cur.close()
        conn.close()

    return conversation


@router.get("/conversations/{conversation_id}/messages")
def list_messages(conversation_id: int, user=Depends(get_current_user)):
    conn = get_connection()
    cur = conn.cursor()

    try:
        find_conversation_for_user(cur, conversation_id, user["user_id"])
        cur.execute(
            """
            SELECT message_id, sender_id, body, created_at
            FROM messages
            WHERE conversation_id = %s
            ORDER BY created_at, message_id
            """,
            (conversation_id,),
        )
        messages = cur.fetchall()
    finally:
        cur.close()
        conn.close()

    for message in messages:
        message["is_mine"] = message["sender_id"] == user["user_id"]

    return messages


@router.post("/conversations/{conversation_id}/messages", status_code=201)
def send_message(conversation_id: int, request: MessageRequest, user=Depends(get_current_user)):
    body = request.body.strip()

    if body == "":
        raise HTTPException(status_code=422, detail="Message cannot be empty")
    if len(body) > 1000:
        raise HTTPException(status_code=422, detail="Message must be 1000 characters or less")

    conn = get_connection()
    cur = conn.cursor()

    try:
        find_conversation_for_user(cur, conversation_id, user["user_id"])
        cur.execute(
            """
            INSERT INTO messages (conversation_id, sender_id, body)
            VALUES (%s, %s, %s)
            RETURNING message_id, sender_id, body, created_at
            """,
            (conversation_id, user["user_id"], body),
        )
        message = cur.fetchone()
        conn.commit()
    finally:
        cur.close()
        conn.close()

    message["is_mine"] = True
    return message
