from backend.app.mcp_types import (
    SearchResult,
    MenuResult,
    CartUpdateResult,
    CartResult,
    PreviewResult,
    PlaceOrderResult,
    TrackOrderResult,
    CancelOrderResult,
)

from contextvars import ContextVar

from mcp.server.fastmcp import FastMCP

from backend.app.database import SessionLocal
from backend.app.auth import get_user_by_token

from uuid import UUID

from backend.app.restaurant_service import (
    search_restaurants as search_restaurants_service,
    get_menu as get_menu_service
)

from backend.app.cart_service import (
    add_to_cart as add_to_cart_service,
    view_cart as view_cart_service
)

from backend.app.order_service import (
    preview_order as preview_order_service,
    place_order as place_order_service,
    track_order as track_order_service,
    cancel_order as cancel_order_service
)
import os


import json
from typing import Annotated
from mcp.types import CallToolResult, TextContent


def structured_response(data):

    return CallToolResult(
        content=[
            TextContent(
                type="text",
                text=json.dumps(data, ensure_ascii=False)
            )
        ],
        structuredContent=data
    )



# Store the authenticated user's token
# separately for each incoming request
current_token = ContextVar(
    "current_token",
    default=None
)


# Initialize MCP server
mcp = FastMCP(
    name="Twiggy Genie",
    instructions=(
        "AI-powered food ordering platform. "
        "Respect dietary restrictions, allergies and budgets. "
        "Always preview an order and obtain explicit user "
        "confirmation before placing it."
    ),
    stateless_http=True,
    json_response=True,
    streamable_http_path="/"
)
# Allow the trusted production hostname
# while retaining DNS rebinding protection.

public_host = os.getenv("RENDER_EXTERNAL_HOSTNAME")

transport_security = getattr(
    mcp.settings,
    "transport_security",
    None
)

if public_host and transport_security:

    transport_security.allowed_hosts.extend([
        public_host,
        f"{public_host}:443"
    ])

    transport_security.allowed_origins.extend([
        f"https://{public_host}",
        f"https://{public_host}:443"
    ])


# Authentication middleware
class MCPAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization", b""
        ).decode("latin-1")

        scheme, _, token = authorization.partition(" ")

        if scheme.lower() != "bearer" or not token.strip():
            await self.unauthorized(send)
            return

        token = token.strip()

        with SessionLocal() as db:
            user = get_user_by_token(token, db)

            if user is None:
                await self.unauthorized(send)
                return

        # Set token for this request only
        context = current_token.set(token)

        try:
            await self.app(scope, receive, send)

        finally:
            current_token.reset(context)

    async def unauthorized(self, send):

        await send({
            "type": "http.response.start",
            "status": 401,
            "headers": [
                (b"content-type", b"application/json"),
                (b"www-authenticate", b"Bearer")
            ]
        })

        await send({
            "type": "http.response.body",
            "body": b'{"error":"Invalid or missing bearer token"}'
        })


# Retrieve authenticated user inside MCP tools
def get_mcp_user(db):

    token = current_token.get()

    if not token:
        raise PermissionError("Authentication required")

    user = get_user_by_token(token, db)

    if user is None:
        raise PermissionError("Invalid authentication token")

    return user



# ==========================================
# MCP TOOL 1: SEARCH RESTAURANTS
# ==========================================

@mcp.tool()
def search_restaurants(
    cuisine: str | None = None,
    query: str | None = None,
    limit: int = 10,
    dish_query: str | None = None,
    min_spice_level: int | None = None,
    max_eta_minutes: int | None = None,
    max_total: int | None = None,
    quantity: int = 1,
    min_rating: float | None = None,
    min_dish_rating: float | None = None,
    veg_type: str | None = None
) -> Annotated[CallToolResult, SearchResult]:
    """
    Search open restaurants and matching dishes
    in the authenticated user's city.

    Automatically enforces dietary restrictions,
    allergies and the authenticated user's budget.

    Parameters:
    cuisine: Filter by cuisine.
    query: Restaurant name, cuisine or food name.
    dish_query: Strict dish-name search, such as
        chicken biryani or masala dosa.
    min_spice_level: Minimum spice level from 0 to 5.
        Use 3 for spicy and 4 for very spicy.
    max_eta_minutes: Maximum simulated delivery time.
    max_total: Maximum total including delivery.
        Cannot increase the authenticated user's budget.
    quantity: Number of portions requested.
    min_rating: Minimum restaurant rating, 0 to 5.
    min_dish_rating: Minimum dish rating, 0 to 5.
    veg_type: Narrow results to veg, egg or nonveg.
        Cannot override the authenticated dietary profile.
    limit: Maximum number of restaurants returned.

    Returns matching dishes with IDs, allergen
    metadata, prices and estimated delivery times.

    An empty result means no eligible matches were
    found for the supplied filters.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        results = search_restaurants_service(
            db,
            user,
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

        return structured_response({
            "restaurants": results
        })

# ==========================================
# MCP TOOL 2: GET MENU
# ==========================================

@mcp.tool()
def get_menu(restaurant_id: str) -> Annotated[CallToolResult, MenuResult]:
    """
    Get eligible menu items from a restaurant.

    Unsafe or unaffordable dishes are automatically excluded.
    Use a restaurant ID returned by search_restaurants.
    """

    with SessionLocal() as db:
        user = get_mcp_user(db)

        return structured_response(get_menu_service(
            db, user, restaurant_id
        ))


# ==========================================
# MCP TOOL 3: ADD TO CART
# ==========================================
@mcp.tool()
def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    set_quantity: bool = False,
    replace_dish_id: str | None = None
) -> Annotated[CallToolResult, CartUpdateResult]:
    """
    Manage items in the authenticated user's cart.

    Default behaviour adds the requested quantity.

    To change an existing item's total quantity,
    set set_quantity=True and supply the desired quantity.

    To remove an existing dish, set set_quantity=True
    and quantity=0.

    To swap dishes, supply the new dish_id and the
    existing replace_dish_id. The existing quantity
    is preserved automatically.

    Dietary restrictions, allergens, city, restaurant
    availability and delivery-inclusive budget are enforced.

    Replacements are atomic. A rejected replacement
    does not remove the original cart item.
    """

    with SessionLocal() as db:

        user = get_mcp_user(db)

        return structured_response(add_to_cart_service(
            db,
            user,
            dish_id,
            quantity,
            set_quantity=set_quantity,
            replace_dish_id=replace_dish_id
        ))



# ==========================================
# MCP TOOL 4: VIEW CART
# ==========================================

@mcp.tool()
def view_cart() -> Annotated[CallToolResult, CartResult]:
    """
    View the authenticated user's cart, quantities,
    subtotal, budget and remaining budget.
    """

    with SessionLocal() as db:
        user = get_mcp_user(db)

        return structured_response(view_cart_service(db, user))


# ==========================================
# MCP TOOL 5: PREVIEW ORDER
# ==========================================

@mcp.tool()
def preview_order() -> Annotated[CallToolResult, PreviewResult]:
    """
    Preview the current cart before placing an order.

    Returns items, delivery fee, total cost, estimated
    delivery time and a temporary confirmation ID.

    Show the preview to the user and obtain explicit
    confirmation before calling place_order.
    """

    with SessionLocal() as db:
        user = get_mcp_user(db)

        return structured_response(preview_order_service(db, user))


# ==========================================
# MCP TOOL 6: PLACE ORDER
# ==========================================

@mcp.tool()
def place_order(
    confirmation_id: str,
    confirmed: bool = False,
    high_value_confirmed: bool = False
) -> Annotated[CallToolResult, PlaceOrderResult]:
    """
    Place an order using a valid confirmation ID.

    Set confirmed to true ONLY after the user explicitly
    approves the displayed order preview.

    Orders above INR 2000 require additional explicit
    confirmation before high_value_confirmed is true.

    Never invent or assume user confirmation.
    """

    try:
        confirmation_uuid = UUID(confirmation_id)

    except ValueError:
        return structured_response({"error": "Invalid confirmation ID format"})

    with SessionLocal() as db:
        user = get_mcp_user(db)

        return structured_response(place_order_service(
            db,
            user,
            confirmation_uuid,
            confirmed,
            high_value_confirmed
        ))


# ==========================================
# MCP TOOL 7: TRACK ORDER
# ==========================================

@mcp.tool()
def track_order(order_id: str) -> Annotated[CallToolResult, TrackOrderResult]:
    """
    Track an existing order belonging to the user.

    Returns simulated delivery status, ordered items,
    estimated delivery time and cancellation eligibility.
    """

    try:
        order_uuid = UUID(order_id)

    except ValueError:
        return structured_response({"error": "Invalid order ID format"})

    with SessionLocal() as db:
        user = get_mcp_user(db)

        return structured_response(track_order_service(
            db, user, order_uuid
        ))


# ==========================================
# MCP TOOL 8: CANCEL ORDER
# ==========================================

@mcp.tool()
def cancel_order(order_id: str) -> Annotated[CallToolResult, CancelOrderResult]:
    """
    Cancel an order belonging to the authenticated user.

    Only orders in PLACED or ACCEPTED status can be
    cancelled. Call only when the user requests cancellation.
    """

    try:
        order_uuid = UUID(order_id)

    except ValueError:
        return structured_response({"error": "Invalid order ID format"})

    with SessionLocal() as db:
        user = get_mcp_user(db)

        return structured_response(cancel_order_service(
            db, user, order_uuid
        ))