import datetime
from fastapi import APIRouter, HTTPException, Depends, Response, status
from pydantic import BaseModel
from typing import Dict, Any
from app.config import settings

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Simple 2-user seed accounts for initial private release
PRESEEDED_USERS = {
    "me@domain.com": "password123",
    "wife@domain.com": "password123"
}

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/login")
async def login(req: LoginRequest, response: Response):
    expected_pass = PRESEEDED_USERS.get(req.email.lower())
    if not expected_pass or expected_pass != req.password:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    # Set secure HTTP-only session cookie
    response.set_cookie(
        key="session_token",
        value=f"user_session_{req.email}",
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 7 # 7 days
    )
    return {"status": "SUCCESS", "email": req.email, "message": "Successfully logged in"}

@router.post("/logout")
async def logout(response: Response):
    response.delete_cookie(key="session_token")
    return {"status": "SUCCESS", "message": "Logged out"}

@router.get("/me")
async def get_me():
    return {"email": "me@domain.com", "role": "USER", "is_authenticated": True}
