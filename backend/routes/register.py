# register.py
# Explanation:
# - Handles user registration and OTP verification.
# - Registration stores a bcrypt-hashed password and status=pending, generates a time-limited OTP,
#   and sends it via email. OTP verification activates the user and cleans up the OTP.
# - Writes audit logs for registration and OTP actions.

from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, Request

from database import get_db
from schemas import RegisterRequest, RegisterResponse, VerifyOtpRequest
from utils import hash_password, generate_otp, send_email, log_action

router = APIRouter()


@router.post("/register", response_model=RegisterResponse)
async def register(payload: RegisterRequest, request: Request):
    db = get_db()

    # Check existing user
    if await db["users"].find_one({"email": payload.email}):
        raise HTTPException(status_code=400, detail="Email already registered")
    if await db["users"].find_one({"username": payload.username}):
        raise HTTPException(status_code=400, detail="Username already taken")

    password_hash = hash_password(payload.password)

    user_doc = {
        "first_name": payload.first_name,
        "last_name": payload.last_name,
        "email": payload.email,
        "username": payload.username,
        "phone": payload.phone,
        "password_hash": password_hash,
        "status": "pending",
        "created_at": datetime.now(tz=timezone.utc),
    }

    res = await db["users"].insert_one(user_doc)
    user_id = str(res.inserted_id)

    otp = generate_otp(6)
    expires_at = datetime.now(tz=timezone.utc) + timedelta(minutes=10)
    await db["otps"].insert_one({
        "email": payload.email,
        "code": otp,
        "type": "registration",
        "expires_at": expires_at,
        "created_at": datetime.now(tz=timezone.utc),
    })

    send_email(
        to_email=payload.email,
        subject="Your verification code",
        body=f"Your OTP is {otp}. It expires in 10 minutes.",
    )

    await log_action(db, "register", user_id=user_id, email=payload.email, ip=request.client.host)
    await log_action(db, "otp_request", user_id=user_id, email=payload.email, ip=request.client.host, details={"type": "registration"})

    return {"message": "Registered successfully. Please verify the OTP sent to your email."}


@router.post("/verify-otp")
async def verify_otp(payload: VerifyOtpRequest, request: Request):
    db = get_db()
    otp_doc = await db["otps"].find_one({"email": payload.email, "type": "registration"})
    if not otp_doc:
        raise HTTPException(status_code=400, detail="OTP not found")
    if otp_doc["code"] != payload.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")
    if datetime.now(tz=timezone.utc) > otp_doc["expires_at"]:
        raise HTTPException(status_code=400, detail="OTP expired")

    user = await db["users"].find_one({"email": payload.email})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    await db["users"].update_one({"_id": user["_id"]}, {"$set": {"status": "active"}})
    await db["otps"].delete_one({"_id": otp_doc["_id"]})

    await log_action(db, "otp_verify", user_id=str(user["_id"]), email=payload.email, ip=request.client.host, details={"type": "registration"})

    return {"message": "Account verified. You can now log in."}
