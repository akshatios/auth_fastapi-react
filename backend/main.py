# main.py
# Explanation:
# - Main entry point for the FastAPI app.
# - Loads environment variables, sets up CORS to allow the React frontend, and initializes
#   MongoDB on startup.
# - Registers route modules: register, login (includes /home), forgot-password, and OAuth.
# - Provides a simple /health endpoint.

import os
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from database import init_db
from routes import register as register_routes
from routes import login as login_routes
from routes import forget_password as forget_routes
from routes import oauth as oauth_routes

load_dotenv()

app = FastAPI(title="Auth API", version="1.0.0")

origins = [os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup():
    await init_db()


# Mount routers
app.include_router(register_routes.router, prefix="", tags=["auth-register"]) 
app.include_router(login_routes.router, prefix="", tags=["auth-login"]) 
app.include_router(forget_routes.router, prefix="", tags=["auth-forget"]) 
app.include_router(oauth_routes.router, prefix="", tags=["oauth"]) 


@app.get("/health")
async def health():
    return {"status": "ok", "time": datetime.utcnow().isoformat()}
