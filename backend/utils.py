# utils.py
# Explanation:
# - Central utilities used across routes:
#   * Password hashing and verification with bcrypt (passlib)
#   * JWT creation/decoding for access and refresh tokens with expirations
#   * OTP generator for registration and password reset flows
#   * SMTP email sender (with console fallback in dev)
#   * SHA-256 helper to store only hashed refresh tokens for security
#   * Simple in-memory rate limiter (dev/demo); use Redis for prod
#   * log_action helper to persist structured audit logs in MongoDB

import os
import smtplib
import ssl
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Any, Dict, Optional

import jwt
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

JWT_SECRET = os.getenv("JWT_SECRET", "change_this_secret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))


# Password hashing

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# JWT helpers

def create_access_token(subject: Dict[str, Any], expires_minutes: Optional[int] = None) -> str:
    expire = datetime.now(tz=timezone.utc) + timedelta(minutes=expires_minutes or ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {**subject, "exp": expire, "type": "access"}
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def create_refresh_token(subject: Dict[str, Any], expires_days: Optional[int] = None) -> str:
    expire = datetime.now(tz=timezone.utc) + timedelta(days=expires_days or REFRESH_TOKEN_EXPIRE_DAYS)
    jti = secrets.token_hex(16)
    to_encode = {**subject, "exp": expire, "type": "refresh", "jti": jti}
    return jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])


# OTP helpers

def generate_otp(length: int = 6) -> str:
    return ''.join(secrets.choice('0123456789') for _ in range(length))


# Email sending via SMTP

def send_email(to_email: str, subject: str, body: str) -> None:
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    from_addr = os.getenv("SMTP_FROM", username)

    if not host or not username or not password or not from_addr:
        # In development, fallback to console logging
        print(f"[EMAIL DEV] To: {to_email}\nSubject: {subject}\n\n{body}")
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_email
    msg.set_content(body)

    context = ssl.create_default_context()
    with smtplib.SMTP(host, port) as server:
        server.starttls(context=context)
        server.login(username, password)
        server.send_message(msg)


# Token storage helpers

def sha256(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


# Simple in-memory rate limiter (IP + action) - for demo/dev only
from collections import defaultdict, deque

_rate_buckets = defaultdict(lambda: deque(maxlen=100))


def allow_action(ip: str, action: str, limit: int, per_seconds: int) -> bool:
    key = f"{ip}:{action}"
    now = datetime.now(tz=timezone.utc).timestamp()
    dq = _rate_buckets[key]
    # Remove timestamps older than window
    while dq and now - dq[0] > per_seconds:
        dq.popleft()
    if len(dq) >= limit:
        return False
    dq.append(now)
    return True


async def log_action(db, action: str, *, user_id: Optional[str] = None, email: Optional[str] = None, ip: Optional[str] = None, details: Optional[dict] = None):
    await db["logs"].insert_one({
        "action": action,
        "user_id": user_id,
        "email": email,
        "ip": ip,
        "timestamp": datetime.now(tz=timezone.utc),
        "details": details or {}
    })
