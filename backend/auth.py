# auth.py
# Explanation:
# - Dependency to extract and validate the access token from HttpOnly cookie (or Authorization header fallback).
# - Ensures token type is 'access' and not expired. Returns the user id (sub) for protected routes.

from datetime import datetime, timezone
from typing import Optional

from fastapi import Depends, HTTPException, Request, status

from database import get_db
from utils import decode_token


async def get_current_user_id(request: Request):
    token: Optional[str] = request.cookies.get("access_token")
    if not token:
        # Try Authorization header as fallback
        auth = request.headers.get("Authorization", "")
        if auth.lower().startswith("bearer "):
            token = auth.split(" ", 1)[1]
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")
        exp = payload.get("exp")
        if exp and datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(tz=timezone.utc):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
        return payload.get("sub")  # should be user_id
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
