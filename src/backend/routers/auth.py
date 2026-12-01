"""
Authentication endpoints for the High School Management System API
"""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Dict, Any, Optional

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from pydantic import BaseModel

from ..database import sessions_collection, teachers_collection, verify_password

router = APIRouter(
    prefix="/auth",
    tags=["auth"]
)


class LoginCredentials(BaseModel):
    username: str
    password: str


def require_session(session_token: Optional[str] = Cookie(None)) -> Dict[str, Any]:
    """Resolve an unexpired, server-issued session."""
    if not session_token:
        raise HTTPException(status_code=401, detail="Authentication required")
    token_hash = hashlib.sha256(session_token.encode()).hexdigest()
    session = sessions_collection.find_one({
        "_id": token_hash,
        "expires_at": {"$gt": datetime.now(timezone.utc)},
    })
    teacher = teachers_collection.find_one({"_id": session["username"]}) if session else None
    if not teacher:
        raise HTTPException(status_code=401, detail="Authentication required")
    return {
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"],
    }


@router.post("/login")
def login(request: Request, response: Response, credentials: LoginCredentials) -> Dict[str, Any]:
    """Login a teacher account"""
    username, password = credentials.username, credentials.password
    if not username or not password:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    # Find the teacher in the database
    teacher = teachers_collection.find_one({"_id": username})

    # Verify password using Argon2 verifier from database.py
    if not teacher or not verify_password(teacher.get("password", ""), password):
        raise HTTPException(
            status_code=401, detail="Invalid username or password")

    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=12)
    sessions_collection.insert_one({
        "_id": hashlib.sha256(token.encode()).hexdigest(),
        "username": username,
        "expires_at": expires_at,
    })
    response.set_cookie(
        "session_token", token, max_age=12 * 60 * 60, httponly=True,
        secure=request.url.scheme == "https", samesite="strict", path="/",
    )

    return {
        "username": teacher["username"],
        "display_name": teacher["display_name"],
        "role": teacher["role"]
    }


@router.get("/check-session")
def check_session(session_token: Optional[str] = Cookie(None)) -> Dict[str, Any]:
    """Check the current authenticated session."""
    return require_session(session_token)


@router.post("/logout")
def logout(response: Response, session_token: Optional[str] = Cookie(None)) -> Dict[str, str]:
    """Revoke the current session."""
    if session_token:
        token_hash = hashlib.sha256(session_token.encode()).hexdigest()
        sessions_collection.delete_one({"_id": token_hash})
    response.delete_cookie("session_token", path="/")
    return {"message": "Logged out"}
