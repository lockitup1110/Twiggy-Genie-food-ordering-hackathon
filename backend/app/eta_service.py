
from math import radians, sin, cos, sqrt, asin, ceil

DELIVERY_SPEED = 20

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


def calculate_distance(lat1, lng1, lat2, lng2):

    lat1, lng1, lat2, lng2 = map(
        radians, [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2)
        * sin(dlng / 2) ** 2
    )

    return 6371 * 2 * asin(sqrt(min(1, a)))


def estimate_delivery(city, restaurant, prep_minutes):

    coordinates = CITY_COORDINATES.get(
        city.strip().lower()
    )

    if coordinates is None:
        return None

    user_lat, user_lng = coordinates

    distance = calculate_distance(
        user_lat,
        user_lng,
        restaurant.lat,
        restaurant.lng
    )

    travel_minutes = ceil(
        distance / DELIVERY_SPEED * 60
    )

    return {
        "distance_km": round(distance, 2),
        "prep_minutes": prep_minutes,
        "travel_minutes": travel_minutes,
        "eta_minutes": prep_minutes + travel_minutes,
        "eta_is_simulated": True
    }
