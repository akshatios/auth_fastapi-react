# login.py
# Explanation:
# - This router handles login, token refresh, logout, and a protected /home route.
# - Login verifies the user's email and password (bcrypt), checks status (must be active),
#   issues JWT access and refresh tokens, stores a hashed refresh token in MongoDB, and
#   sets HttpOnly cookies so the browser automatically sends them on requests.
# - Refresh token endpoint reads the refresh token from the HttpOnly cookie, verifies
#   it and that it is still valid + present in DB, then issues a new access token and
#   updates cookies. This helps avoid re-login when access token expires.
# - Logout clears cookies and removes (blacklists) the refresh token record from MongoDB.
# - /home is a protected route using access token (from HttpOnly cookie) via dependency.
# - Rate limiting is applied to login to mitigate brute-force attempts.

from datetime import datetime, timedelta, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, HTTPException, Request, Response, Depends, status

from database import get_db
from schemas import LoginRequest, TokenResponse
from utils import verify_password, create_access_token, create_refresh_token, sha256, allow_action, log_action
from auth import get_current_user_id

router = APIRouter()

# Helper to set cookies consistently

def set_token_cookies(response: Response, access_token: str, refresh_token: Optional[str] = None):
    # For local dev on http://localhost we cannot set secure=True; set based on origin
    secure = False
    samesite = "lax"
    # Access token - short lived (default 15 minutes)
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=secure,
        samesite=samesite,
        max_age=60 * 20,  # 20 minutes
        path="/",
    )
    if refresh_token:
        # Refresh token - longer lived (default 7 days)
        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=secure,
            samesite=samesite,
            max_age=60 * 60 * 24 * 7,
            path="/",
        )


def clear_token_cookies(response: Response):
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, request: Request):
    db = get_db()

    # Rate limit: 5 attempts per 60 seconds per IP
    if not allow_action(request.client.host, "login", limit=5, per_seconds=60):
        raise HTTPException(status_code=429, detail="Too many login attempts. Please try again later.")

    user = await db["users"].find_one({"email": payload.email})
    if not user:
        await log_action(db, "login_failed", email=payload.email, ip=request.client.host)
        raise HTTPException(status_code=400, detail="Invalid credentials")

    if user.get("status") != "active":
        raise HTTPException(status_code=403, detail="Account not verified. Please verify OTP.")

    if not verify_password(payload.password, user.get("password_hash", "")):
        await log_action(db, "login_failed", user_id=str(user["_id"]), email=user["email"], ip=request.client.host)
        raise HTTPException(status_code=400, detail="Invalid credentials")

    sub = {"sub": str(user["_id"]) }
    access_token = create_access_token(sub)
    refresh_token = create_refresh_token(sub)

    # Persist refresh token (hashed) to allow logout/blacklist and track devices
    expires_at = datetime.now(tz=timezone.utc) + timedelta(days=7)
    await db["tokens"].insert_one({
        "user_id": str(user["_id"]),
        "refresh_token": sha256(refresh_token),
        "user_agent": request.headers.get("user-agent"),
        "created_at": datetime.now(tz=timezone.utc),
        "expires_at": expires_at,
    })

    response = Response()
    set_token_cookies(response, access_token, refresh_token)

    await log_action(db, "login", user_id=str(user["_id"]), email=user["email"], ip=request.client.host)

    # Return tokens also in body (some clients may read it), though cookies are authoritative
    response.media_type = "application/json"
    response.body = (
        f'{{"access_token":"{access_token}","refresh_token":"{refresh_token}","token_type":"bearer","expires_in":900}}'.encode()
    )
    return response


@router.post("/refresh-token", response_model=TokenResponse)
async def refresh_token(request: Request):
    db = get_db()
    refresh_token = request.cookies.get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=401, detail="No refresh token")

    # Verify token structure/signature
    from utils import decode_token  # local import to avoid circular
    try:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user_id = payload.get("sub")
        jti = payload.get("jti")
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    # Check DB for token existence and expiry
    hashed = sha256(refresh_token)
    token_doc = await db["tokens"].find_one({"user_id": user_id, "refresh_token": hashed})
    if not token_doc:
        raise HTTPException(status_code=401, detail="Refresh token revoked")
    if datetime.now(tz=timezone.utc) > token_doc["expires_at"]:
        # Expired - cleanup
        await db["tokens"].delete_one({"_id": token_doc["_id"]})
        raise HTTPException(status_code=401, detail="Refresh token expired")

    # Issue new access token
    access_token = create_access_token({"sub": user_id})
    response = Response()
    set_token_cookies(response, access_token)

    # Return body for completeness
    response.media_type = "application/json"
    response.body = (
        f'{{"access_token":"{access_token}","refresh_token":"","token_type":"bearer","expires_in":900}}'.encode()
    )
    return response


@router.post("/logout")
async def logout(request: Request):
    db = get_db()
    refresh_token = request.cookies.get("refresh_token")

    if refresh_token:
        try:
            from utils import decode_token
            payload = decode_token(refresh_token)
            user_id = payload.get("sub")
        except Exception:
            user_id = None
        # Delete token record if present
        await db["tokens"].delete_one({"refresh_token": sha256(refresh_token)})
        if user_id:
            await log_action(db, "logout", user_id=user_id, ip=request.client.host)

    response = Response(content='{"message":"Logged out"}', media_type="application/json")
    clear_token_cookies(response)
    return response


@router.get("/home")
async def home(current_user_id: str = Depends(get_current_user_id)):
    # Example protected response
    return {"message": "Welcome to the protected home!", "user_id": current_user_id}
