import os
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
from database import get_connection

load_dotenv()

AUTH0_DOMAIN = os.getenv("AUTH0_DOMAIN")
AUTH0_AUDIENCE = os.getenv("AUTH0_AUDIENCE")

jwks_client = jwt.PyJWKClient(f"https://{AUTH0_DOMAIN}/.well-known/jwks.json")
bearer = HTTPBearer(auto_error=False)


def verify_token(credentials=Depends(bearer)):
    if credentials is None:
        raise HTTPException(status_code=401, detail="You are not logged in")

    token = credentials.credentials

    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=AUTH0_AUDIENCE,
            issuer=f"https://{AUTH0_DOMAIN}/",
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return payload


def get_current_user(payload=Depends(verify_token)):
    auth0_id = payload["sub"]

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT * FROM users WHERE auth0_id = %s", (auth0_id,))
    user = cur.fetchone()

    if user is None:
        cur.execute(
            "INSERT INTO users (auth0_id) VALUES (%s) RETURNING *",
            (auth0_id,),
        )
        user = cur.fetchone()
        conn.commit()

    cur.close()
    conn.close()
    return user


def require_role(role):
    def check_role(user=Depends(get_current_user)):
        if user["role"] != role:
            raise HTTPException(status_code=403, detail=f"Only {role}s can do this")
        return user

    return check_role
