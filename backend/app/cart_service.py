
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import User, Dish, Cart, CartItem
from backend.app.safety import validate_dish
from backend.app.pricing import (
    calculate_delivery_fee,
    calculate_total
)


# Retrieve authenticated user's cart
def get_cart(db: Session, user: User):

    return db.scalar(
        select(Cart).where(Cart.user_id == user.id)
    )


# Calculate cart subtotal
def calculate_subtotal(cart):

    if cart is None:
        return Decimal("0.00")

    return sum(
        (
            item.dish.price * item.quantity
            for item in cart.items
        ),
        Decimal("0.00")
    )


# Retrieve distinct restaurants in cart
def get_cart_restaurants(cart):

    if cart is None:
        return set()

    return {
        item.dish.restaurant_id
        for item in cart.items
    }


# View cart
def view_cart(db: Session, user: User):

    cart = get_cart(db, user)

    items = []

    if cart:
        for item in cart.items:
            items.append({
                "dish_id": item.dish_id,
                "name": item.dish.name,
                "restaurant_id": item.dish.restaurant_id,
                "quantity": item.quantity,
                "unit_price": float(item.dish.price),
                "total_price": float(
                    item.dish.price * item.quantity
                )
            })

    subtotal = calculate_subtotal(cart)

    restaurant_ids = get_cart_restaurants(cart)

    delivery_fee = calculate_delivery_fee(
        restaurant_ids
    )

    total = calculate_total(
        subtotal,
        restaurant_ids
    )

    return {
        "cart_id": str(cart.id) if cart else None,
        "items": items,
        "total_items": sum(
            item["quantity"] for item in items
        ),
        "subtotal": float(subtotal),
        "delivery_fee": float(delivery_fee),
        "total": float(total),
        "budget": float(user.budget),
        "remaining_budget": float(
            user.budget - total
        )
    }


# Add dish to cart
# Add, update, remove or replace a cart item
def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    set_quantity: bool = False,
    replace_dish_id: str | None = None
):

    if quantity < 0 or quantity > 20:
        return {"error": "Invalid quantity"}

    if quantity == 0 and not set_quantity:
        return {"error": "Invalid quantity"}

    if replace_dish_id and set_quantity:
        return {"error": "Choose either replacement or quantity update"}

    if replace_dish_id == dish_id:
        return {"error": "Select a different replacement dish"}

    try:

        # Serialize all cart changes for this user
        db.execute(
            select(User.id)
            .where(User.id == user.id)
            .with_for_update()
        )

        cart = get_cart(db, user)

        existing = {
            item.dish_id: item
            for item in cart.items
        } if cart else {}

        current = {
            key: {
                "dish": item.dish,
                "quantity": item.quantity
            }
            for key, item in existing.items()
        }

        # Work on a proposed cart before modifying the database
        proposed = {
            key: dict(value)
            for key, value in current.items()
        }

        # Remove an existing item
        if set_quantity and quantity == 0:

            if dish_id not in proposed:
                db.rollback()
                return {"error": "Dish is not in your cart"}

            del proposed[dish_id]

        else:

            dish = db.get(Dish, dish_id)

            if dish is None:
                db.rollback()
                return {"error": "Dish not found"}

            allowed, reason = validate_dish(user, dish)

            if not allowed:
                db.rollback()
                return {"error": reason}

            if dish.restaurant.city.lower() != user.city.lower():

                db.rollback()

                return {
                    "error": "Restaurant is outside user's city"
                }

            previous_quantity = (
                proposed[dish_id]["quantity"]
                if dish_id in proposed else 0
            )

            if replace_dish_id:

                if replace_dish_id not in proposed:

                    db.rollback()

                    return {
                        "error": "Dish to replace is not in your cart"
                    }

                # Preserve the number of portions being replaced
                replacement_quantity = proposed[
                    replace_dish_id
                ]["quantity"]

                del proposed[replace_dish_id]

                new_quantity = (
                    previous_quantity
                    + replacement_quantity
                )

            elif set_quantity:

                if dish_id not in proposed:
                    db.rollback()
                    return {"error": "Dish is not in your cart"}

                new_quantity = quantity

            else:

                new_quantity = previous_quantity + quantity

            if new_quantity > 20:

                db.rollback()

                return {
                    "error": "Maximum quantity per dish is 20"
                }

            proposed[dish_id] = {
                "dish": dish,
                "quantity": new_quantity
            }

        # Calculate the proposed delivery-inclusive total
        subtotal = sum(
            (
                item["dish"].price * item["quantity"]
                for item in proposed.values()
            ),
            Decimal("0.00")
        )

        restaurant_ids = {
            item["dish"].restaurant_id
            for item in proposed.values()
        }

        delivery_fee = calculate_delivery_fee(
            restaurant_ids
        )

        total = calculate_total(
            subtotal,
            restaurant_ids
        )

        if total > user.budget:

            budget = float(user.budget)

            db.rollback()

            return {
                "error": "Budget exceeded including delivery fee",
                "requested_subtotal": float(subtotal),
                "delivery_fee": float(delivery_fee),
                "requested_total": float(total),
                "budget": budget
            }

        # Create cart only after validation
        if cart is None:

            cart = Cart(user_id=user.id)

            db.add(cart)
            db.flush()

        # Remove deleted or replaced items
        for key, item in existing.items():

            if key not in proposed:
                db.delete(item)

        # Persist updated quantities and new items
        for key, item in proposed.items():

            if key in existing:

                existing[key].quantity = item["quantity"]

            else:

                db.add(
                    CartItem(
                        cart_id=cart.id,
                        dish_id=key,
                        quantity=item["quantity"]
                    )
                )

        db.commit()

    except Exception:

        db.rollback()
        raise

    if replace_dish_id:
        message = "Dish replaced successfully"
    elif set_quantity and quantity == 0:
        message = "Dish removed successfully"
    elif set_quantity:
        message = "Quantity updated successfully"
    else:
        message = "Dish added successfully"

    return {
        "message": message,
        "cart": view_cart(db, user)
    }