from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.models import Restaurant, Dish, User
from backend.app.safety import validate_dish
from backend.app.pricing import DELIVERY_FEE


# Search restaurants based on user preferences
def search_restaurants(
    db: Session,
    user: User,
    cuisine: str = None,
    query: str = None,
    limit: int = 10
):

    statement = (
        select(Restaurant)
        .options(selectinload(Restaurant.dishes))
        .where(
            Restaurant.city.ilike(user.city),
            Restaurant.is_open.is_(True)
        )
        .order_by(
            Restaurant.rating.desc(),
            Restaurant.id
        )
    )

    if cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    restaurants = db.scalars(statement).all()

    results = []

    for restaurant in restaurants:

        eligible_dishes = []

        for dish in restaurant.dishes:

            allowed, reason = validate_dish(user, dish)

            if not allowed:
                continue

            if dish.price + DELIVERY_FEE > user.budget:
                continue

            eligible_dishes.append(dish)

        if not eligible_dishes:
            continue

        # Match restaurant, cuisine or eligible dish names
        if query:

            keyword = query.strip().lower()

            matches = (
                keyword in restaurant.name.lower()
                or keyword in restaurant.cuisine.lower()
                or any(
                    keyword in dish.name.lower()
                    for dish in eligible_dishes
                )
            )

            if not matches:
                continue

        results.append({
            "restaurant_id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "price_band": restaurant.price_band,
            "eligible_dishes": len(eligible_dishes),
            "minimum_price": float(
                min(d.price for d in eligible_dishes)
            )
        })

    return results[:max(1, min(limit, 50))]


# Retrieve a restaurant's eligible menu
def get_menu(
    db: Session,
    user: User,
    restaurant_id: str
):

    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        return {
            "error": "Restaurant not found"
        }

    if restaurant.city.lower() != user.city.lower():
        return {
            "error": "Restaurant is outside user's city"
        }

    if not restaurant.is_open:
        return {
            "error": "Restaurant is closed"
        }

    menu = []

    for dish in restaurant.dishes:

        allowed, reason = validate_dish(user, dish)

        if not allowed:
            continue

        if dish.price > user.budget:
            continue

        menu.append({
            "dish_id": dish.id,
            "name": dish.name,
            "veg_type": dish.veg_type,
            "jain_friendly": dish.jain_friendly,
            "spice_level": dish.spice_level,
            "allergens": dish.allergens,
            "price": float(dish.price),
            "prep_minutes": dish.prep_minutes,
            "rating": dish.rating
        })

    menu.sort(key=lambda dish: dish["rating"], reverse=True)

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total_eligible_dishes": len(menu),
        "dishes": menu
    }