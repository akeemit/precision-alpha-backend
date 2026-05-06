import secrets
from fastapi import Header, HTTPException
from .database import get_db

TOKENS = {}

def create_token(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    TOKENS[token] = user_id
    return token

def get_current_user(authorization: str = Header(default="")) -> dict:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing auth token")
    token = authorization.replace("Bearer ", "").strip()
    user_id = TOKENS.get(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    conn = get_db()
    row = conn.execute("SELECT id, email, plan FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=401, detail="User not found")
    return dict(row)
