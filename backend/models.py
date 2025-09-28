# models.py
# Explanation:
# - Documents the expected MongoDB document shapes for clarity using Pydantic models.
# - Not enforced by MongoDB, but useful for typing and understanding structure.

from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field

class UserModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    first_name: str
    last_name: str
    email: str
    username: str
    phone: Optional[str] = None
    password_hash: Optional[str] = None
    status: Literal["pending", "active"] = "pending"
    google_id: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class OTPModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    email: str
    code: str
    type: Literal["registration", "password_reset"]
    expires_at: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)


class LogModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    action: Literal[
        "register",
        "login",
        "login_failed",
        "otp_request",
        "otp_verify",
        "forgot_password",
        "reset_password",
        "logout",
        "google_login",
    ]
    user_id: Optional[str] = None
    email: Optional[str] = None
    ip: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    details: Optional[dict] = None


class TokenModel(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    refresh_token: str  # stored as hashed for security
    user_agent: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: datetime
