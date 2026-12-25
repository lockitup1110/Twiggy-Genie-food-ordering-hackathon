from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.models import User, Dish, Cart, CartItem
from backend.app.safety import validate_dish


# Retrieve the authenticated user's cart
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

    return {
        "cart_id": str(cart.id) if cart else None,
        "items": items,
        "total_items": sum(
            item["quantity"] for item in items
        ),
        "subtotal": float(subtotal),
        "budget": float(user.budget),
        "remaining_budget": float(
            user.budget - subtotal
        )
    }


# Add dish to cart
def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1
):

    # 1. Validate quantity
    if quantity < 1 or quantity > 20:
        return {"error": "Invalid quantity"}

    # 2. Check whether dish exists
    dish = db.get(Dish, dish_id)

    if dish is None:
        return {"error": "Dish not found"}

    # 3. Validate diet, allergens and restaurant status
    allowed, reason = validate_dish(user, dish)

    if not allowed:
        return {"error": reason}

    # 4. Validate restaurant city
    if dish.restaurant.city.lower() != user.city.lower():
        return {
            "error": "Restaurant is outside user's city"
        }

    try:
        # Lock user row to serialize cart updates
        db.execute(
            select(User.id)
            .where(User.id == user.id)
            .with_for_update()
        )

        # 5. Retrieve existing cart
        cart = get_cart(db, user)

        # 6. Calculate new subtotal
        current_subtotal = calculate_subtotal(cart)

        additional_cost = dish.price * quantity

        new_subtotal = current_subtotal + additional_cost

        # 7. Enforce user budget
        if new_subtotal > user.budget:
            db.rollback()

            return {
                "error": "Budget exceeded",
                "current_subtotal": float(current_subtotal),
                "additional_cost": float(additional_cost),
                "requested_subtotal": float(new_subtotal),
                "budget": float(user.budget)
            }

        # 8. Create cart if it does not exist
        if cart is None:
            cart = Cart(user_id=user.id)

            db.add(cart)
            db.flush()

        # 9. Check whether dish is already in cart
        existing_item = db.scalar(
            select(CartItem).where(
                CartItem.cart_id == cart.id,
                CartItem.dish_id == dish_id
            )
        )

        # 10. Update quantity or create new item
        if existing_item:
            existing_item.quantity += quantity

        else:
            new_item = CartItem(
                cart_id=cart.id,
                dish_id=dish_id,
                quantity=quantity
            )

            db.add(new_item)

        # 11. Save changes
        db.commit()

    except Exception:
        db.rollback()
        raise

    # 12. Return updated cart
    return {
        "message": "Dish added successfully",
        "cart": view_cart(db, user)
    }