# forget_password.py
# Explanation:
# - This router provides two endpoints: /forgot-password to request an OTP for password reset,
#   and /reset-password to verify the OTP and set a new password.
# - We store OTPs with an explicit expiry in the `otps` collection and rate-limit the request
#   endpoint to mitigate abuse.
# - New passwords are hashed with bcrypt via passlib.

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Request

from database import get_db
from schemas import ForgotPasswordRequest, ResetPasswordRequest
from utils import generate_otp, send_email, hash_password, allow_action, log_action

router = APIRouter()


@router.post("/forgot-password")
async def forgot_password(payload: ForgotPasswordRequest, request: Request):
    db = get_db()

    # Rate limit: 3 per 5 minutes per IP
    if not allow_action(request.client.host, "forgot_password", limit=3, per_seconds=300):
        raise HTTPException(status_code=429, detail="Too many OTP requests. Please try again later.")

    user = await db["users"].find_one({"email": payload.email})
    if not user:
        # Don't leak whether user exists
        return {"message": "If the email exists, an OTP has been sent."}

    otp = generate_otp(6)
    expires_at = datetime.now(tz=timezone.utc) + timedelta(minutes=10)

    # Upsert OTP of type password_reset
    await db["otps"].update_one(
        {"email": payload.email, "type": "password_reset"},
        {"$set": {"code": otp, "expires_at": expires_at, "created_at": datetime.now(tz=timezone.utc)}},
        upsert=True,
    )

    send_email(
        to_email=payload.email,
        subject="Password reset code",
        body=f"Your password reset OTP is {otp}. It expires in 10 minutes.",
    )

    await log_action(db, "otp_request", user_id=str(user["_id"]), email=payload.email, ip=request.client.host, details={"type": "password_reset"})
    await log_action(db, "forgot_password", user_id=str(user["_id"]), email=payload.email, ip=request.client.host)

    return {"message": "If the email exists, an OTP has been sent."}


@router.post("/reset-password")
async def reset_password(payload: ResetPasswordRequest, request: Request):
    db = get_db()

    otp_doc = await db["otps"].find_one({"email": payload.email, "type": "password_reset"})
    if not otp_doc:
        raise HTTPException(status_code=400, detail="OTP not found")

    if otp_doc["code"] != payload.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    if datetime.now(tz=timezone.utc) > otp_doc["expires_at"]:
        raise HTTPException(status_code=400, detail="OTP expired")

    user = await db["users"].find_one({"email": payload.email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    new_hash = hash_password(payload.new_password)
    await db["users"].update_one({"_id": user["_id"]}, {"$set": {"password_hash": new_hash}})
    await db["otps"].delete_one({"_id": otp_doc["_id"]})

    await log_action(db, "reset_password", user_id=str(user["_id"]), email=payload.email, ip=request.client.host)

    return {"message": "Password reset successful. You can now log in."}
