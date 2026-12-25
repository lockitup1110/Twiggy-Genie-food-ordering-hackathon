from decimal import Decimal

# Delivery fee charged per distinct restaurant
DELIVERY_FEE = Decimal("30.00")


def calculate_delivery_fee(restaurant_ids):

    return DELIVERY_FEE * len(set(restaurant_ids))


def calculate_total(subtotal, restaurant_ids):

    return subtotal + calculate_delivery_fee(
        restaurant_ids
    )