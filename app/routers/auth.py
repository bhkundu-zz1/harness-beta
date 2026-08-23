from fastapi.routing import APIRouter
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime, timedelta
import secrets
import hashlib

# Simplified in-memory 'database'
_db = []
class User:
    def __init__(self, email: str, hashed_pw: str, status: str, activation_token: str, newsletter_opt_in: bool):
        self.email = email
        self.hashed_pw = hashed_pw
        self.status = status
        self.activation_token = activation_token
        self.token_expiry = datetime.utcnow() + timedelta(hours=24)
        self.newsletter_opt_in = newsletter_opt_in
        self.roles = []
    def __repr__(self):
        return f"<User {self.email} ({self.status})>"

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    newsletterOptIn: Optional[bool] = False

# Basic validators
def validate_password(pw: str) -> bool:
    if len(pw) < 8:
        return False
    has_upper = any(c.isupper() for c in pw)
    has_lower = any(c.islower() for c in pw)
    has_digit = any(c.isdigit() for c in pw)
    has_special = any(not c.isalnum() for c in pw)
    return all([has_upper, has_lower, has_digit, has_special])

@router.post("/register")
async def register(req: RegisterRequest):
    # Email uniqueness check (case-insensitive)
    if any(u.email.lower() == req.email.lower() for u in _db):
        return {"error": "Email already registered"}
    if not validate_password(req.password):
        return {"error": "Weak password"}
    hashed = hashlib.sha256(req.password.encode()).hexdigest()
    token = secrets.token_urlsafe(32)
    user = User(email=req.email, hashed_pw=hashed, status="pending_activation", activation_token=token, newsletter_opt_in=req.newsletterOptIn or False)
    _db.append(user)
    # Pretend to send email
    print(f"Sending activation link: /activate?token={token}")
    return {"message": "Registration pending activation. Check your email."}

@router.get("/activate")
async def activate(token: str):
    for u in _db:
        if u.activation_token == token and datetime.utcnow() < u.token_expiry:
            u.status = "active"
            u.roles.append("reader")
            return {"message": "Account activated"}
    return {"error": "Invalid or expired token"}
