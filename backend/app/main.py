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


from contextlib import asynccontextmanager

from backend.app.mcp_server import (
    mcp,
    MCPAuthMiddleware
)

from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


import logging

from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from backend.app.auth import bearer_scheme
from backend.app.schemas import ChatRequest
from backend.app.agent import chat



@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():

        print("Twiggy Genie MCP server started")

        yield

# Initialize the FastAPI application
app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP",
    version="1.0.0",
    lifespan=lifespan,
    swagger_ui_parameters={
        "persistAuthorization": True
    }
)

from backend.app.account_api import router as account_router

app.include_router(account_router)
# Root endpoint
# Production frontend directory
FRONTEND_DIST = (
    Path(__file__).resolve().parents[2]
    / "frontend"
    / "dist"
)


# Root endpoint
@app.get("/")
def root():

    index_file = FRONTEND_DIST / "index.html"

    if index_file.is_file():
        return FileResponse(index_file)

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
    dish_query: Optional[str] = None,
    limit: int = Query(default=10, ge=1, le=50),
    min_spice_level: Optional[int] = Query(default=None, ge=0, le=5),
    max_eta_minutes: Optional[int] = Query(default=None, gt=0),
    max_total: Optional[int] = Query(default=None, gt=0),
    quantity: int = Query(default=1, ge=1, le=20),
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    min_dish_rating: Optional[float] = Query(default=None, ge=0, le=5),
    veg_type: Optional[str] = Query(
        default=None,
        pattern="^(veg|egg|nonveg)$"
    ),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return search_restaurants(
        db=db,
        user=user,
        cuisine=cuisine,
        query=query,
        limit=limit,
        dish_query=dish_query,
        min_spice_level=min_spice_level,
        max_eta_minutes=max_eta_minutes,
        max_total=max_total,
        quantity=quantity,
        min_rating=min_rating,
        min_dish_rating=min_dish_rating,
        veg_type=veg_type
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
        request.quantity,
        set_quantity=request.set_quantity,
        replace_dish_id=request.replace_dish_id
    )

# View user's cart
@app.get("/api/cart")
def get_user_cart(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return view_cart(db, user)

from backend.app.schemas import PlaceOrderRequest

from backend.app.order_service import (
    preview_order,
    place_order
)


@app.post("/api/orders/preview")
def preview_user_order(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return preview_order(db, user)


@app.post("/api/orders/place")
def place_user_order(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return place_order(
        db,
        user,
        request.confirmation_id,
        request.confirmed,
        request.high_value_confirmed
    )

from uuid import UUID

from backend.app.order_service import (
    track_order,
    cancel_order
)


@app.get("/api/orders/{order_id}/track")
def track_user_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return track_order(db, user, order_id)


@app.post("/api/orders/{order_id}/cancel")
def cancel_user_order(
    order_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user)
):

    return cancel_order(db, user, order_id)

# Mount authenticated MCP server
from backend.app.group_api import router as group_router

app.include_router(group_router)

app.mount(
    "/mcp",
    MCPAuthMiddleware(
        mcp.streamable_http_app()
    )
)

logger = logging.getLogger(__name__)


@app.post("/api/chat")
async def chat_endpoint(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer_scheme
    ),
    user: User = Depends(get_current_user)
):

    message = request.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    try:

        result = await chat(
            credentials.credentials,
            message
        )

        return result

    except Exception:

        logging.exception("Agent request failed")

        raise HTTPException(
            status_code=503,
            detail=(
                "The assistant is temporarily unavailable. "
                "Check your cart or order status before retrying."
            )
        )
# Serve the production React frontend
# Keep this after all API and MCP routes.
if FRONTEND_DIST.is_dir():

    app.mount(
        "/",
        StaticFiles(
            directory=str(FRONTEND_DIST),
            html=True
        ),
        name="frontend"
    )

# Support both /mcp and /mcp/ without redirects
class MCPPathMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if (
            scope["type"] == "http"
            and scope["path"] == "/mcp"
        ):
            scope = dict(scope)
            scope["path"] = "/mcp/"
            scope["raw_path"] = b"/mcp/"

        await self.app(scope, receive, send)


app.add_middleware(MCPPathMiddleware)