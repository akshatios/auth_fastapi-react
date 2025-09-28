# oauth.py
# Explanation:
# - Implements Google OAuth2 login by redirecting to Google's authorization endpoint,
#   and handling the callback to exchange the code for tokens and fetch user profile.
# - If a user does not exist, we auto-register them (marked active) using their Google
#   email and sub (google_id). Password is not set for Google-only users.
# - On success, we issue access and refresh tokens (HttpOnly cookies) like normal login.

import os
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request, Response

from database import get_db
from utils import create_access_token, create_refresh_token, sha256, log_action

router = APIRouter()


GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


def set_token_cookies(response: Response, access_token: str, refresh_token: str):
    secure = False
    samesite = "lax"
    response.set_cookie("access_token", access_token, httponly=True, secure=secure, samesite=samesite, max_age=60*20, path="/")
    response.set_cookie("refresh_token", refresh_token, httponly=True, secure=secure, samesite=samesite, max_age=60*60*24*7, path="/")


@router.get("/google-login")
async def google_login():
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    if not client_id or not redirect_uri:
        raise HTTPException(status_code=500, detail="Google OAuth not configured")

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "consent",
    }
    url = f"{GOOGLE_AUTH_URL}?{urlencode(params)}"
    return {"auth_url": url}


@router.get("/auth/google/callback")
async def google_callback(code: str, request: Request):
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")

    if not all([client_id, client_secret, redirect_uri]):
        raise HTTPException(status_code=500, detail="Google OAuth not configured")

    # Exchange code for tokens
    async with httpx.AsyncClient(timeout=10) as client:
        token_resp = await client.post(GOOGLE_TOKEN_URL, data={
            "code": code,
            "client_id": client_id,
            "client_secret": client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        })
        if token_resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to exchange token")
        token_json = token_resp.json()
        access_token = token_json.get("access_token")
        if not access_token:
            raise HTTPException(status_code=400, detail="Invalid token response")

        # Fetch userinfo
        userinfo_resp = await client.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
        if userinfo_resp.status_code != 200:
            raise HTTPException(status_code=400, detail="Failed to fetch user info")
        profile = userinfo_resp.json()

    email = profile.get("email")
    sub = profile.get("sub")  # Google's unique user ID
    given_name = profile.get("given_name") or ""
    family_name = profile.get("family_name") or ""

    if not email or not sub:
        raise HTTPException(status_code=400, detail="Google profile incomplete")

    db = get_db()
    user = await db["users"].find_one({"email": email})

    if not user:
        # Auto-register new Google user
        user_doc = {
            "first_name": given_name,
            "last_name": family_name,
            "email": email,
            "username": email.split("@")[0],
            "phone": None,
            "password_hash": None,
            "status": "active",
            "google_id": sub,
            "created_at": datetime.now(tz=timezone.utc),
        }
        res = await db["users"].insert_one(user_doc)
        user_id = str(res.inserted_id)
    else:
        user_id = str(user["_id"])
        # If existing user, ensure google_id is set
        if not user.get("google_id"):
            await db["users"].update_one({"_id": user["_id"]}, {"$set": {"google_id": sub}})

    # Issue tokens and persist refresh token
    sub_payload = {"sub": user_id}
    app_access = create_access_token(sub_payload)
    app_refresh = create_refresh_token(sub_payload)

    expires_at = datetime.now(tz=timezone.utc) + timedelta(days=7)
    await db["tokens"].insert_one({
        "user_id": user_id,
        "refresh_token": sha256(app_refresh),
        "user_agent": request.headers.get("user-agent"),
        "created_at": datetime.now(tz=timezone.utc),
        "expires_at": expires_at,
    })

    response = Response(content='{"message":"Google login successful"}', media_type="application/json")
    set_token_cookies(response, app_access, app_refresh)

    await log_action(db, "google_login", user_id=user_id, email=email, ip=request.client.host)

    return response
