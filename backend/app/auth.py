import secrets
import hashlib

from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User
from backend.app.schemas import EvalTokenRequest


# Extract bearer token from HTTP headers
bearer_scheme = HTTPBearer(auto_error=False)


# Generate a secure random token
def generate_token():

    return secrets.token_urlsafe(32)


# Convert token into SHA-256 hash
def hash_token(token: str):

    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# Create a fresh user and return their token
def create_eval_user(
    profile: EvalTokenRequest,
    db: Session
):

    token = generate_token()

    user = User(
        diet=profile.diet,
        allergens=profile.allergens,
        city=profile.city,
        budget=profile.budget,
        token_hash=hash_token(token)
    )

    db.add(user)

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return token


# Find user associated with a token
def get_user_by_token(token: str, db: Session):

    token_hash = hash_token(token)

    statement = select(User).where(
        User.token_hash == token_hash
    )

    return db.scalar(statement)


# Authenticate incoming API requests
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):

    if credentials is None:

        raise HTTPException(
            status_code=401,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"}
        )

    user = get_user_by_token(
        credentials.credentials,
        db
    )

    if user is None:

        raise HTTPException(
            status_code=401,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"}
        )

    return user