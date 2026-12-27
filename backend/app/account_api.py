from decimal import Decimal
import hashlib
import hmac
import re
import secrets
import time

from threading import Lock

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request
)

from pydantic import (
    BaseModel,
    Field,
    SecretStr,
    field_validator
)

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import User, UserAccount, OrderConfirmation
from backend.app.cart_service import view_cart
from backend.app.schemas import EvalTokenRequest

from backend.app.auth import (
    generate_token,
    hash_token,
    get_current_user
)


router = APIRouter(
    prefix="/api/auth",
    tags=["Authentication"]
)

ITERATIONS = 600000


# Basic per-process authentication throttling
attempts = {}
attempts_lock = Lock()


def throttle(request):

    now = time.monotonic()

    client = (
        request.client.host
        if request.client else "unknown"
    )

    with attempts_lock:

        for key in list(attempts):

            recent = [
                timestamp for timestamp in attempts[key]
                if now - timestamp < 60
            ]

            if recent:
                attempts[key] = recent
            else:
                del attempts[key]

        recent = attempts.setdefault(client, [])

        if len(recent) >= 20:

            raise HTTPException(
                status_code=429,
                detail="Too many authentication attempts. Try again shortly."
            )

        recent.append(now)


# Secure password hashing
def hash_password(password):

    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS
    )

    return (
        f"pbkdf2_sha256${ITERATIONS}$"
        f"{salt.hex()}${digest.hex()}"
    )


def verify_password(password, stored):

    try:

        algorithm, iterations, salt, expected = (
            stored.split("$")
        )

        if algorithm != "pbkdf2_sha256":
            return False

        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt),
            int(iterations)
        )

        return hmac.compare_digest(
            digest.hex(),
            expected
        )

    except (ValueError, TypeError):

        return False


# Reduce timing differences for unknown accounts
DUMMY_HASH = hash_password(
    secrets.token_urlsafe(32)
)


def normalize_email(value):

    email = value.strip().lower()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        raise ValueError("Enter a valid email address")

    return email


# Signup input
class RegisterRequest(EvalTokenRequest):

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Enter your name")
        return value


    email: str = Field(max_length=254)

    password: SecretStr = Field(
        min_length=8,
        max_length=128
    )

    address: str = Field(
        min_length=5,
        max_length=500
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        return normalize_email(value)

    @field_validator("address")
    @classmethod
    def validate_address(cls, value):

        value = value.strip()

        if len(value) < 5:
            raise ValueError("Enter a valid address")

        return value


# Login input
class LoginRequest(BaseModel):

    email: str = Field(max_length=254)

    password: SecretStr = Field(
        min_length=1,
        max_length=128
    )

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        return normalize_email(value)


# Do not expose password hashes or token hashes
class AccountProfile(BaseModel):

    name: str | None = None

    email: str | None = None
    address: str | None = None
    city: str
    diet: str
    allergens: list[str]
    budget: float


class AccountResponse(BaseModel):

    token: str
    profile: AccountProfile


def profile_data(user, account=None):

    return {
        "name": account.name if account else None,
        "email": account.email if account else None,
        "address": account.address if account else None,
        "city": user.city,
        "diet": user.diet,
        "allergens": user.allergens,
        "budget": float(user.budget)
    }


# Register a new account
@router.post(
    "/register",
    response_model=AccountResponse,
    status_code=201
)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db)
):

    throttle(request)

    existing = db.scalar(
        select(UserAccount).where(
            UserAccount.email == payload.email
        )
    )

    if existing is not None:

        raise HTTPException(
            status_code=409,
            detail="An account already exists for this email."
        )

    token = generate_token()

    user = User(
        diet=payload.diet,
        allergens=payload.allergens,
        city=payload.city,
        budget=payload.budget,
        token_hash=hash_token(token)
    )

    try:

        db.add(user)
        db.flush()

        account = UserAccount(
            user_id=user.id,
            name=payload.name,
            email=payload.email,
            password_hash=hash_password(
                payload.password.get_secret_value()
            ),
            address=payload.address
        )

        db.add(account)
        db.commit()

    except IntegrityError:

        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Unable to create account."
        )

    return {
        "token": token,
        "profile": profile_data(user, account)
    }


# Log into an existing account
@router.post(
    "/login",
    response_model=AccountResponse
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db)
):

    throttle(request)

    account = db.scalar(
        select(UserAccount).where(
            UserAccount.email == payload.email
        )
    )

    stored = (
        account.password_hash
        if account else DUMMY_HASH
    )

    valid = verify_password(
        payload.password.get_secret_value(),
        stored
    )

    if account is None or not valid:

        raise HTTPException(
            status_code=401,
            detail="Invalid email or password."
        )

    user = account.user

    # Rotate the token without creating another user
    token = generate_token()

    user.token_hash = hash_token(token)

    db.commit()

    return {
        "token": token,
        "profile": profile_data(user, account)
    }


# Retrieve authenticated profile
@router.get(
    "/profile",
    response_model=AccountProfile
)
def get_profile(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    account = db.get(
        UserAccount,
        user.id
    )

    return profile_data(user, account)


# Invalidate the active token on logout
@router.post("/logout")
def logout(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    user.token_hash = hash_token(generate_token())

    db.commit()

    return {"message": "Logged out successfully"}

# Authenticated profile updates

# Authenticated profile updates

from backend.app.schemas import DietType
from backend.app.cart_service import get_cart
from backend.app.safety import validate_dish


class ProfileUpdateRequest(BaseModel):

    name: str | None = Field(
        default=None, min_length=1, max_length=100
    )

    address: str | None = Field(
        default=None, min_length=5, max_length=500
    )

    city: str | None = None
    diet: DietType | None = None

    allergens: list[str] | None = Field(
        default=None, max_length=30
    )

    budget: Decimal | None = Field(
        default=None,
        gt=0,
        le=100000,
        max_digits=10,
        decimal_places=2
    )

    @field_validator("name", "address")
    @classmethod
    def validate_text(cls, value):

        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("This field cannot be empty")

        return value

    @field_validator("city")
    @classmethod
    def validate_city(cls, value):

        if value is None:
            return None

        cities = [
            "Bengaluru", "Mumbai", "Delhi",
            "Hyderabad", "Chennai", "Pune"
        ]

        for city in cities:
            if city.lower() == value.strip().lower():
                return city

        raise ValueError("Unsupported delivery city")

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):

        if values is None:
            return None

        return sorted({
            value.strip().lower()
            for value in values
            if value.strip()
        })


@router.patch(
    "/profile",
    response_model=AccountProfile
)
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    locked_user = db.scalar(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    account = db.get(UserAccount, user.id)

    if account is None:
        raise HTTPException(
            status_code=403,
            detail="A registered account is required."
        )

    cart = get_cart(db, locked_user)
    cart_details = view_cart(db, locked_user)

    new_city = payload.city or locked_user.city
    new_diet = payload.diet or locked_user.diet

    new_allergens = (
        payload.allergens
        if payload.allergens is not None
        else locked_user.allergens
    )

    new_budget = (
        payload.budget
        if payload.budget is not None
        else locked_user.budget
    )

    new_address = (
        payload.address
        if payload.address is not None
        else account.address
    )

    if new_budget < Decimal(str(cart_details["total"])):

        raise HTTPException(
            status_code=409,
            detail="Budget cannot be lower than your current cart total."
        )

    if (
        cart and cart.items
        and new_city != locked_user.city
    ):

        raise HTTPException(
            status_code=409,
            detail="Remove existing cart items before changing your delivery city."
        )

    safety_changed = (
        new_diet != locked_user.diet
        or set(new_allergens) != set(locked_user.allergens)
    )

    preferences_changed = (
        safety_changed
        or new_city != locked_user.city
        or new_budget != locked_user.budget
        or new_address != account.address
    )

    locked_user.city = new_city
    locked_user.diet = new_diet
    locked_user.allergens = new_allergens
    locked_user.budget = new_budget

    # Validate existing cart against updated preferences
    if safety_changed and cart:

        for item in cart.items:

            allowed, reason = validate_dish(
                locked_user,
                item.dish
            )

            if not allowed:

                dish_name = item.dish.name

                db.rollback()

                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"{dish_name} conflicts with your new "
                        "preferences. Remove it from your cart "
                        "before applying these changes."
                    )
                )

    if payload.name is not None:
        account.name = payload.name

    account.address = new_address

    # Never allow old previews after preference changes
    if preferences_changed:

        db.execute(
            update(OrderConfirmation)
            .where(
                OrderConfirmation.user_id == user.id,
                OrderConfirmation.used.is_(False)
            )
            .values(used=True)
        )

    db.commit()

    return profile_data(locked_user, account)