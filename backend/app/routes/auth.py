from datetime import datetime, timedelta
import os
from typing import Optional

from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr
import jwt


router = APIRouter()


class SignupRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


def create_jwt_token(subject: str) -> str:
    secret = os.getenv("JWT_SECRET", "dev_secret")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    expires_minutes = int(os.getenv("JWT_EXPIRES_MINUTES", "120"))
    payload = {
        "sub": subject,
        "exp": datetime.utcnow() + timedelta(minutes=expires_minutes),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


@router.post("/signup", response_model=TokenResponse)
def signup(payload: SignupRequest):
    # TODO: Save user to Supabase (hashed password). Placeholder for now.
    token = create_jwt_token(payload.email)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    # TODO: Validate against Supabase. Placeholder accepts any credentials.
    if not form_data.username:
        raise HTTPException(status_code=400, detail="username required")
    token = create_jwt_token(form_data.username)
    return TokenResponse(access_token=token)


