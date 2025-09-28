# database.py
# Explanation:
# - Initializes an async MongoDB connection with motor and exposes get_db() for routes.
# - Ensures indexes for users (email/username unique), otps, tokens, and logs.
# - Called on app startup to prepare the DB connection.

import os
from typing import Optional
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from dotenv import load_dotenv

load_dotenv()

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


async def init_db():
    global _client, _db
    if _client:
        return
    uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = os.getenv("MONGODB_DB", "authdb")

    _client = AsyncIOMotorClient(uri)
    _db = _client[db_name]

    # Ensure indexes
    await _db["users"].create_index("email", unique=True)
    await _db["users"].create_index("username", unique=True)
    await _db["otps"].create_index([("email", 1), ("type", 1)])
    await _db["tokens"].create_index("user_id")
    await _db["tokens"].create_index("expires_at")
    await _db["logs"].create_index("user_id")


def get_db() -> AsyncIOMotorDatabase:
    global _db
    if _db is None:
        raise RuntimeError("Database not initialized. Call init_db() on startup.")
    return _db
