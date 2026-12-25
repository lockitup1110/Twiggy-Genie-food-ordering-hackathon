from backend.app.schemas import AddToCartRequest

from backend.app.cart_service import (
    add_to_cart,
    view_cart
)

from fastapi import Query
from typing import Optional

from backend.app.models import User
from backend.app.auth import get_current_user

from backend.app.restaurant_service import (
    search_restaurants,
    get_menu
)
from fastapi import Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db

from backend.app.schemas import (
    EvalTokenRequest,
    EvalTokenResponse
)

from backend.app.auth import create_eval_user

from fastapi import FastAPI

# Initialize the FastAPI application
app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP",
    version="1.0.0"
)


# Root endpoint
@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie",
        "version": "1.0.0"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "twiggy-genie-backend"
    }
@app.post(
    "/api/eval/token",
    response_model=EvalTokenResponse,
    tags=["Authentication"]
)
def issue_eval_token(
    profile: EvalTokenRequest,
    db: Session = Depends(get_db)
):

    token = create_eval_user(profile, db)

    return {"token": token}

@app.get(
    "/api/restaurants",
    tags=["Restaurants"]
)
def restaurant_search(
    cuisine: Optional[str] = None,
    query: Optional[str] = None,
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return search_restaurants(
        db=db,
        user=user,
        cuisine=cuisine,
        query=query,
        limit=limit
    )


@app.get(
    "/api/restaurants/{restaurant_id}/menu",
    tags=["Restaurants"]
)
def restaurant_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return get_menu(
        db=db,
        user=user,
        restaurant_id=restaurant_id
    )





# Add dish to cart
@app.post("/api/cart/add")
def add_cart_item(
    request: AddToCartRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return add_to_cart(
        db,
        user,
        request.dish_id,
        request.quantity
    )


# View user's cart
@app.get("/api/cart")
def get_user_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return view_cart(db, user)