from typing_extensions import TypedDict


class DishResult(TypedDict):
    dish_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: float
    total_with_delivery: float
    prep_minutes: int
    eta_minutes: int | None
    eta_is_simulated: bool
    rating: float


class MatchingDish(DishResult):
    requested_quantity: int
    requested_total_with_delivery: float


class RestaurantResult(TypedDict):
    restaurant_id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    price_band: int
    eligible_dishes: int
    minimum_price: float
    minimum_total_with_delivery: float
    minimum_eta_minutes: int | None
    eta_is_simulated: bool
    matching_dishes: list[MatchingDish]


class SearchResult(TypedDict):
    restaurants: list[RestaurantResult]


class ErrorResult(TypedDict, total=False):
    error: str


class MenuResult(ErrorResult, total=False):
    restaurant_id: str
    restaurant_name: str
    total_eligible_dishes: int
    dishes: list[DishResult]


class CartItemResult(TypedDict):
    dish_id: str
    name: str
    restaurant_id: str
    quantity: int
    unit_price: float
    total_price: float


class CartResult(TypedDict):
    cart_id: str | None
    items: list[CartItemResult]
    total_items: int
    subtotal: float
    delivery_fee: float
    total: float
    budget: float
    remaining_budget: float


class CartUpdateResult(ErrorResult, total=False):
    message: str
    cart: CartResult
    current_subtotal: float
    additional_cost: float
    requested_subtotal: float
    delivery_fee: float
    requested_total: float
    subtotal: float
    total: float
    budget: float
    dish_id: str


class PreviewItem(TypedDict):
    dish_id: str
    restaurant_id: str
    dish_name: str
    quantity: int
    unit_price: str
    total_price: str


class PreviewResult(ErrorResult, total=False):
    message: str
    confirmation_id: str
    items: list[PreviewItem]
    subtotal: float
    delivery_fee: float
    total: float
    budget: float
    remaining_budget: float
    eta_minutes: int
    prep_minutes: int
    travel_minutes: int
    distance_km: float
    eta_is_simulated: bool
    expires_at: str
    requires_confirmation: bool
    requires_extra_confirmation: bool
    dish_id: str


class PlaceOrderResult(ErrorResult, total=False):
    message: str
    order_id: str
    status: str
    subtotal: float
    delivery_fee: float
    total: float
    eta_minutes: int
    budget: float
    dish_id: str


class TrackItem(TypedDict):
    dish_id: str
    name: str
    quantity: int
    unit_price: float
    total_price: float


class TrackOrderResult(ErrorResult, total=False):
    order_id: str
    status: str
    items: list[TrackItem]
    subtotal: float
    delivery_fee: float
    total: float
    eta_minutes: int
    created_at: str
    can_cancel: bool
    simulation: bool


class CancelOrderResult(ErrorResult, total=False):
    message: str
    order_id: str
    status: str
    cancelled_at: str