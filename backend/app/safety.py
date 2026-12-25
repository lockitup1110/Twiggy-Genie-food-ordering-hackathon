from backend.app.models import User, Dish


SUPPORTED_ALLERGENS = {
    "dairy",
    "egg",
    "gluten",
    "peanut",
    "shellfish",
    "soy",
    "tree_nut"
}


# Check dietary compatibility
def check_diet(user: User, dish: Dish):

    if user.diet == "veg":
        return dish.veg_type == "veg"

    if user.diet == "jain":
        return (
            dish.veg_type == "veg"
            and dish.jain_friendly
        )

    if user.diet == "eggetarian":
        return dish.veg_type in {"veg", "egg"}

    if user.diet == "nonveg":
        return dish.veg_type in {
            "veg", "egg", "nonveg"
        }

    return False


# Check allergen compatibility
def check_allergens(user: User, dish: Dish):

    user_allergens = set(user.allergens or [])

    # Block when an allergy cannot be verified
    if user_allergens - SUPPORTED_ALLERGENS:
        return False

    if dish.allergens is None:
        return False

    dish_allergens = set(dish.allergens)

    # Find common allergens
    conflicts = user_allergens.intersection(
        dish_allergens
    )

    return len(conflicts) == 0


# Centralized safety validation
def validate_dish(user: User, dish: Dish):

    if not check_diet(user, dish):
        return False, "Dietary restriction violation"

    if not check_allergens(user, dish):
        return False, "Allergen safety restriction"

    if not dish.restaurant.is_open:
        return False, "Restaurant is closed"

    return True, "Dish is eligible"