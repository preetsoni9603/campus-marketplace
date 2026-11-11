import os
from typing import Literal
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from database import get_connection
from auth import get_current_user, require_role

load_dotenv()

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:5173")],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RoleRequest(BaseModel):
    role: Literal["buyer", "seller"]
    email: str | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/me")
def read_me(user=Depends(get_current_user)):
    return user


@app.post("/me/role")
def choose_role(request: RoleRequest, user=Depends(get_current_user)):
    if user["role"] is not None:
        raise HTTPException(status_code=400, detail="You already chose a role")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET role = %s, email = %s WHERE user_id = %s RETURNING *",
        (request.role, request.email, user["user_id"]),
    )
    updated_user = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()

    return updated_user


@app.get("/buyer/test")
def buyer_test(user=Depends(require_role("buyer"))):
    return {"message": f"Hello buyer {user['email']}, you can shop here"}


@app.get("/seller/test")
def seller_test(user=Depends(require_role("seller"))):
    return {"message": f"Hello seller {user['email']}, you can manage listings here"}
