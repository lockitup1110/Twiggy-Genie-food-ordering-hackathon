from datetime import datetime, timedelta, timezone
from decimal import Decimal
from math import radians, sin, cos, sqrt, asin, ceil

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import (
    User,
    OrderConfirmation,
    Order,
    OrderItem
)

from backend.app.cart_service import get_cart
from backend.app.safety import validate_dish
from backend.app.pricing import (
    calculate_delivery_fee,
    calculate_total
)



CONFIRMATION_MINUTES = 5
HIGH_VALUE_LIMIT = Decimal("2000.00")
DELIVERY_SPEED = 20

# Representative city-centre coordinates
CITY_COORDINATES = {
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "hyderabad": (17.3850, 78.4867),
    "chennai": (13.0827, 80.2707),
    "pune": (18.5204, 73.8567),
    "kolkata": (22.5726, 88.3639)
}


# Calculate geographical distance in kilometres
def calculate_distance(lat1, lng1, lat2, lng2):

    lat1, lng1, lat2, lng2 = map(
        radians,
        [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2)
        * sin(dlng / 2) ** 2
    )

    return 6371 * 2 * asin(sqrt(min(1, a)))


# Serialize operations belonging to the same user
def lock_user(db, user):

    db.execute(
        select(User.id)
        .where(User.id == user.id)
        .with_for_update()
    )


# Validate cart and calculate order details
def build_order_details(db, user):

    cart = get_cart(db, user)

    if cart is None or not cart.items:
        return {"error": "Cart is empty"}

    city = user.city.strip().lower()

    if city not in CITY_COORDINATES:
        return {
            "error": "Delivery coordinates unavailable"
        }

    user_lat, user_lng = CITY_COORDINATES[city]

    snapshot = []
    subtotal = Decimal("0.00")
    restaurants = set()

    max_prep = 0
    max_distance = 0

    for item in cart.items:

        dish = item.dish
        restaurant = dish.restaurant

        # Revalidate dietary and allergen safety
        allowed, reason = validate_dish(user, dish)

        if not allowed:
            return {
                "error": reason,
                "dish_id": dish.id
            }

        if restaurant.city.lower() != city:
            return {
                "error": "Restaurant outside user's city"
            }

        if item.quantity <= 0:
            return {"error": "Invalid quantity"}

        item_total = dish.price * item.quantity

        subtotal += item_total
        restaurants.add(restaurant.id)

        max_prep = max(
            max_prep,
            dish.prep_minutes
        )

        distance = calculate_distance(
            user_lat,
            user_lng,
            restaurant.lat,
            restaurant.lng
        )

        max_distance = max(
            max_distance,
            distance
        )

        snapshot.append({
            "dish_id": dish.id,
            "restaurant_id": restaurant.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": str(dish.price),
            "total_price": str(item_total)
        })

        # Ensure consistent snapshot comparison
        snapshot.sort(key=lambda item: item["dish_id"])

        delivery_fee = calculate_delivery_fee(restaurants)

        total = calculate_total(subtotal, restaurants)

    if total > user.budget:
        return {
            "error": "Budget exceeded including delivery fee",
            "subtotal": float(subtotal),
            "delivery_fee": float(delivery_fee),
            "total": float(total),
            "budget": float(user.budget)
        }

    travel_minutes = ceil(
        max_distance / DELIVERY_SPEED * 60
    )

    eta = max_prep + travel_minutes

    return {
        "cart": cart,
        "snapshot": snapshot,
        "subtotal": subtotal,
        "delivery_fee": delivery_fee,
        "total": total,
        "eta_minutes": eta,
        "prep_minutes": max_prep,
        "travel_minutes": travel_minutes,
        "distance_km": round(max_distance, 2)
    }


# PREVIEW ORDER
def preview_order(db: Session, user: User):

    try:
        lock_user(db, user)

        details = build_order_details(db, user)

        if "error" in details:
            db.rollback()
            return details

        confirmation = OrderConfirmation(
            user_id=user.id,
            cart_snapshot=details["snapshot"],
            subtotal=details["subtotal"],
            delivery_fee=details["delivery_fee"],
            total=details["total"],
            eta_minutes=details["eta_minutes"],
            expires_at=(
                datetime.now(timezone.utc)
                + timedelta(minutes=CONFIRMATION_MINUTES)
            ),
            used=False
        )

        db.add(confirmation)
        db.commit()
        db.refresh(confirmation)

        return {
            "message": "Order preview generated",
            "confirmation_id": str(confirmation.id),
            "items": details["snapshot"],
            "subtotal": float(confirmation.subtotal),
            "delivery_fee": float(
                confirmation.delivery_fee
            ),
            "total": float(confirmation.total),
            "budget": float(user.budget),
            "remaining_budget": float(
                user.budget - confirmation.total
            ),
            "eta_minutes": confirmation.eta_minutes,
            "prep_minutes": details["prep_minutes"],
            "travel_minutes": details["travel_minutes"],
            "distance_km": details["distance_km"],
            "eta_is_simulated": True,
            "expires_at": confirmation.expires_at.isoformat(),
            "requires_confirmation": True,
            "requires_extra_confirmation": (
                confirmation.total > HIGH_VALUE_LIMIT
            )
        }

    except Exception:
        db.rollback()
        raise


# PLACE ORDER
def place_order(
    db: Session,
    user: User,
    confirmation_id,
    confirmed=False,
    high_value_confirmed=False
):

    if confirmed is not True:
        return {
            "error": "Explicit user confirmation required"
        }

    try:
        lock_user(db, user)

        confirmation = db.scalar(
            select(OrderConfirmation)
            .where(
                OrderConfirmation.id == confirmation_id,
                OrderConfirmation.user_id == user.id
            )
            .with_for_update()
        )

        if confirmation is None:
            db.rollback()
            return {"error": "Invalid confirmation ID"}

        if confirmation.used:
            db.rollback()
            return {"error": "Confirmation already used"}

        if confirmation.expires_at <= datetime.now(
            timezone.utc
        ):
            db.rollback()
            return {
                "error": "Confirmation expired. Preview again."
            }

        if (
            confirmation.total > HIGH_VALUE_LIMIT
            and high_value_confirmed is not True
        ):
            db.rollback()
            return {
                "error": "Additional confirmation required"
            }

        # Revalidate the current cart
        details = build_order_details(db, user)

        if "error" in details:
            db.rollback()
            return details

        # Prevent changes after preview
        if (
            details["snapshot"] != confirmation.cart_snapshot
            or details["total"] != confirmation.total
        ):
            db.rollback()
            return {
                "error": "Cart changed. Generate a new preview."
            }

        order = Order(
            user_id=user.id,
            confirmation_id=confirmation.id,
            status="PLACED",
            subtotal=confirmation.subtotal,
            delivery_fee=confirmation.delivery_fee,
            total=confirmation.total,
            eta_minutes=confirmation.eta_minutes
        )

        db.add(order)
        db.flush()

        # Preserve purchased dish details
        for item in confirmation.cart_snapshot:

            order_item = OrderItem(
                order_id=order.id,
                dish_id=item["dish_id"],
                restaurant_id=item["restaurant_id"],
                dish_name=item["dish_name"],
                quantity=item["quantity"],
                unit_price=Decimal(item["unit_price"]),
                total_price=Decimal(item["total_price"])
            )

            db.add(order_item)

        # Prevent confirmation reuse
        confirmation.used = True

        # Clear the cart
        details["cart"].items.clear()

        db.commit()
        db.refresh(order)

        return {
            "message": "Order placed successfully",
            "order_id": str(order.id),
            "status": order.status,
            "subtotal": float(order.subtotal),
            "delivery_fee": float(order.delivery_fee),
            "total": float(order.total),
            "eta_minutes": order.eta_minutes
        }

    except Exception:
        db.rollback()
        raise

# DELIVERY SIMULATOR

def update_order_status(order):

    # Terminal states must not change
    if order.status in ("CANCELLED", "DELIVERED"):
        return order.status

    elapsed = (
        datetime.now(timezone.utc) - order.created_at
    ).total_seconds()

    if elapsed < 30:
        order.status = "PLACED"

    elif elapsed < 60:
        order.status = "ACCEPTED"

    elif elapsed < 120:
        order.status = "PREPARING"

    elif elapsed < 240:
        order.status = "OUT_FOR_DELIVERY"

    else:
        order.status = "DELIVERED"

    return order.status


# TRACK ORDER

def track_order(db: Session, user: User, order_id):

    try:
        order = db.scalar(
            select(Order)
            .where(
                Order.id == order_id,
                Order.user_id == user.id
            )
            .with_for_update()
        )

        if order is None:
            db.rollback()
            return {"error": "Order not found"}

        update_order_status(order)

        db.commit()
        db.refresh(order)

        items = [
            {
                "dish_id": item.dish_id,
                "name": item.dish_name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
                "total_price": float(item.total_price)
            }
            for item in order.items
        ]

        return {
            "order_id": str(order.id),
            "status": order.status,
            "items": items,
            "subtotal": float(order.subtotal),
            "delivery_fee": float(order.delivery_fee),
            "total": float(order.total),
            "eta_minutes": order.eta_minutes,
            "created_at": order.created_at.isoformat(),
            "can_cancel": order.status in (
                "PLACED", "ACCEPTED"
            ),
            "simulation": True
        }

    except Exception:
        db.rollback()
        raise


# CANCEL ORDER

def cancel_order(db: Session, user: User, order_id):

    try:
        order = db.scalar(
            select(Order)
            .where(
                Order.id == order_id,
                Order.user_id == user.id
            )
            .with_for_update()
        )

        if order is None:
            db.rollback()
            return {"error": "Order not found"}

        update_order_status(order)

        if order.status == "CANCELLED":
            db.rollback()
            return {"error": "Order already cancelled"}

        if order.status not in ("PLACED", "ACCEPTED"):

            current_status = order.status

            db.commit()

            return {
                "error": "Order can no longer be cancelled",
                "status": current_status
            }

        order.status = "CANCELLED"

        order.cancelled_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(order)

        return {
            "message": "Order cancelled successfully",
            "order_id": str(order.id),
            "status": order.status,
            "cancelled_at": order.cancelled_at.isoformat()
        }

    except Exception:
        db.rollback()
        raise