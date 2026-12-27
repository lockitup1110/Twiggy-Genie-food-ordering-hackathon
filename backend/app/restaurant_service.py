from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.app.models import Restaurant, User
from backend.app.safety import validate_dish
from backend.app.pricing import DELIVERY_FEE
from backend.app.eta_service import estimate_delivery


def dish_to_dict(user, restaurant, dish):

    delivery = estimate_delivery(
        user.city,
        restaurant,
        dish.prep_minutes
    )

    return {
        "dish_id": dish.id,
        "name": dish.name,
        "veg_type": dish.veg_type,
        "jain_friendly": dish.jain_friendly,
        "spice_level": dish.spice_level,
        "allergens": dish.allergens,
        "price": float(dish.price),
        "total_with_delivery": float(
            dish.price + DELIVERY_FEE
        ),
        "prep_minutes": dish.prep_minutes,
        "eta_minutes": (
            delivery["eta_minutes"]
            if delivery else None
        ),
        "eta_is_simulated": True,
        "rating": dish.rating
    }


def matches_dish_name(name, query):

    words = query.lower().strip().split()
    name = name.lower()

    return all(word in name for word in words)


# Constraint-aware restaurant and dish discovery
def search_restaurants(
    db: Session,
    user: User,
    cuisine: str = None,
    query: str = None,
    limit: int = 10,
    dish_query: str = None,
    min_spice_level: int = None,
    max_eta_minutes: int = None,
    max_total: int = None,
    quantity: int = 1,
    min_rating: float = None,
    min_dish_rating: float = None,
    veg_type: str = None
):

    if min_rating is not None and not 0 <= min_rating <= 5:
        return []

    if min_dish_rating is not None and not 0 <= min_dish_rating <= 5:
        return []

    if veg_type is not None and veg_type not in ("veg", "egg", "nonveg"):
        return []

    if quantity < 1 or quantity > 20:
        return []

    if max_total is not None and max_total <= 0:
        return []

    if (
        min_spice_level is not None
        and not 0 <= min_spice_level <= 5
    ):
        return []

    if max_eta_minutes is not None and max_eta_minutes <= 0:
        return []

    budget = Decimal(str(user.budget))

    if max_total is not None:
        budget = min(
            budget,
            Decimal(str(max_total))
        )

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

    if min_rating is not None:
        statement = statement.where(
            Restaurant.rating >= min_rating
        )

    restaurants = db.scalars(statement).all()

    results = []

    for restaurant in restaurants:

        eligible_dishes = []

        for dish in restaurant.dishes:

            allowed, _ = validate_dish(user, dish)

            if not allowed:
                continue

            if veg_type and dish.veg_type != veg_type:
                continue

            if min_dish_rating is not None and dish.rating < min_dish_rating:
                continue

            total = (
                dish.price * quantity
                + DELIVERY_FEE
            )

            if total > budget:
                continue

            if dish_query and not matches_dish_name(
                dish.name,
                dish_query
            ):
                continue

            if min_spice_level is not None:

                if dish.spice_level < min_spice_level:
                    continue

            item = dish_to_dict(
                user,
                restaurant,
                dish
            )

            if max_eta_minutes is not None:

                eta = item["eta_minutes"]

                if eta is None or eta > max_eta_minutes:
                    continue

            item["requested_quantity"] = quantity
            item["requested_total_with_delivery"] = float(
                total
            )

            eligible_dishes.append(item)

        if not eligible_dishes:
            continue

        # Backward-compatible restaurant/query search
        if query:

            keyword = query.strip().lower()

            restaurant_match = (
                keyword in restaurant.name.lower()
                or keyword in restaurant.cuisine.lower()
            )

            dish_matches = [
                dish
                for dish in eligible_dishes
                if matches_dish_name(
                    dish["name"],
                    keyword
                )
            ]

            if not restaurant_match and not dish_matches:
                continue

            if not restaurant_match:
                eligible_dishes = dish_matches

        if max_eta_minutes is not None:

            eligible_dishes.sort(
                key=lambda dish: (
                    dish["eta_minutes"],
                    -dish["rating"],
                    dish["price"]
                )
            )

        else:

            eligible_dishes.sort(
                key=lambda dish: (
                    -dish["rating"],
                    dish["price"]
                )
            )

        valid_etas = [
            dish["eta_minutes"]
            for dish in eligible_dishes
            if dish["eta_minutes"] is not None
        ]

        results.append({
            "restaurant_id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "rating": restaurant.rating,
            "is_open": restaurant.is_open,
            "price_band": restaurant.price_band,

            "eligible_dishes": len(eligible_dishes),

            "minimum_price": min(
                dish["price"]
                for dish in eligible_dishes
            ),

            "minimum_total_with_delivery": min(
                dish["requested_total_with_delivery"]
                for dish in eligible_dishes
            ),

            "minimum_eta_minutes": (
                min(valid_etas)
                if valid_etas else None
            ),

            "eta_is_simulated": True,

            # Include the best matching dishes directly
            "matching_dishes": eligible_dishes[:3]
        })

    if max_eta_minutes is not None:

        results.sort(
            key=lambda restaurant: (
                restaurant["minimum_eta_minutes"],
                -restaurant["rating"]
            )
        )

    return results[:max(1, min(limit, 50))]


# Retrieve a restaurant's eligible menu
def get_menu(
    db: Session,
    user: User,
    restaurant_id: str
):

    restaurant = db.get(
        Restaurant,
        restaurant_id
    )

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

        allowed, _ = validate_dish(user, dish)

        if not allowed:
            continue

        if dish.price + DELIVERY_FEE > user.budget:
            continue

        menu.append(
            dish_to_dict(user, restaurant, dish)
        )

    menu.sort(
        key=lambda dish: dish["rating"],
        reverse=True
    )

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "total_eligible_dishes": len(menu),
        "dishes": menu
    }