from dataclasses import dataclass
from datetime import datetime, timezone


HIGH_VALUE_LIMIT = 2000

ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order"
}


@dataclass
class ConfirmationState:

    confirmation_id: str | None = None
    total: float = 0
    expires_at: str | None = None
    approved: bool = False
    extra_approved: bool = False

    def clear(self):

        self.confirmation_id = None
        self.total = 0
        self.expires_at = None
        self.approved = False
        self.extra_approved = False


def is_explicit_confirmation(message: str) -> bool:

    normalized = message.lower().strip().rstrip(".!।")

    accepted = {
        "yes",
        "confirm",
        "yes confirm",
        "yes, confirm",
        "confirm order",
        "confirm my order",
        "yes, confirm my order",
        "yes place the order",
        "yes, place the order",
        "place the order",
        "proceed with the order",
        "yes, proceed",
        "haan",
        "han",
        "haan confirm karo",
        "haan, confirm karo",
        "haan order place karo",
        "haan, order place karo",
        "order confirm karo",
        "हाँ",
        "हां"
    }

    return normalized in accepted


def is_rejection(message: str) -> bool:

    normalized = message.lower().strip().rstrip(".!।")

    return normalized in {
        "no",
        "don't place the order",
        "do not place the order",
        "reject",
        "stop",
        "not now",
        "nahi",
        "nahin",
        "nahin order mat karo",
        "nahin, order mat karo",
        "nahi order mat karo",
        "nahi chahiye",
        "order mat karo",
        "nahi, order mat karo",
        "abhi nahi",
        "नहीं"
    }


def register_preview(state, result):

    state.clear()

    if "error" in result:
        return

    state.confirmation_id = result["confirmation_id"]
    state.total = float(result["total"])
    state.expires_at = result["expires_at"]


def confirmation_expired(state):

    if not state.expires_at:
        return True

    expiry = datetime.fromisoformat(
        state.expires_at.replace("Z", "+00:00")
    )

    return datetime.now(timezone.utc) >= expiry


def process_user_confirmation(state, message):

    if not state.confirmation_id:
        return "NO_PENDING_ORDER"

    if confirmation_expired(state):

        state.clear()
        return "EXPIRED"

    if is_rejection(message):

        state.clear()
        return "REJECTED"

    if not is_explicit_confirmation(message):

        state.clear()
        return "NOT_CONFIRMED"

    if not state.approved:

        state.approved = True

        if state.total > HIGH_VALUE_LIMIT:
            return "EXTRA_CONFIRMATION_REQUIRED"

        return "APPROVED"

    if state.total > HIGH_VALUE_LIMIT:

        state.extra_approved = True

    return "APPROVED"


def validate_tool_call(tool_name, arguments, state):

    if tool_name not in ALLOWED_TOOLS:

        return False, "Unknown or unauthorized tool"

    if tool_name == "place_order":

        if not state.confirmation_id:
            return False, "Order preview required"

        if confirmation_expired(state):

            state.clear()
            return False, "Confirmation expired"

        if not state.approved:
            return False, "Explicit user approval required"

        if (
            arguments.get("confirmation_id")
            != state.confirmation_id
        ):
            return False, "Confirmation ID mismatch"

        if (
            state.total > HIGH_VALUE_LIMIT
            and not state.extra_approved
        ):
            return False, "Additional approval required"

    return True, "Allowed"