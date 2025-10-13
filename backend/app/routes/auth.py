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
    try:
        # Create user in database
        user_id = create_jwt_token(payload.email)
        from app.db.client import create_user
        user_id = create_user(payload.email, payload.password)
        
        # Generate JWT token
        token = create_jwt_token(f"{user_id}:{payload.email}")
        return TokenResponse(access_token=token)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Error creating user")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    if not payload.email or not payload.password:
        raise HTTPException(status_code=400, detail="Email and password required")
    
    try:
        from app.db.client import verify_user
        user_id = verify_user(payload.email, payload.password)
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        # Generate JWT token
        token = create_jwt_token(f"{user_id}:{payload.email}")
        return TokenResponse(access_token=token)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Error during login")


