from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.auth import (
    get_current_user, generate_token, hash_token
)
from backend.app.models import (
    User, Dish, Cart, CartItem, OrderConfirmation
)
from backend.app.group_models import (
    GroupOrder, GroupMember, GroupItem
)
from backend.app.safety import validate_dish
from backend.app.pricing import calculate_total, calculate_delivery_fee
from backend.app.cart_service import get_cart
from backend.app.restaurant_service import search_restaurants

router = APIRouter(
    prefix="/api/groups",
    tags=["Group Ordering"]
)


class CreateGroup(BaseModel):
    name: str = Field(default="Group order", min_length=1, max_length=100)
    display_name: str = Field(min_length=1, max_length=60)
    budget: Decimal = Field(
        gt=0, max_digits=10, decimal_places=2
    )


class JoinGroup(BaseModel):
    invite_code: str = Field(min_length=20, max_length=100)
    display_name: str = Field(min_length=1, max_length=60)


class GroupItemRequest(BaseModel):
    dish_id: str = Field(min_length=1, max_length=100)
    quantity: int = Field(ge=0, le=20)


def fail(message, status=400):
    raise HTTPException(status_code=status, detail=message)


def clean_name(name):
    name = name.strip()
    if not name:
        fail("Enter a display name")
    return name


def ensure_open(group):
    if group.transferred:
        fail("Group already transferred to host cart", 409)

    if group.expires_at <= datetime.now(timezone.utc):
        fail("Group invitation expired", 410)


def lock_group(db, group_id, user):

    group = db.scalar(
        select(GroupOrder)
        .where(GroupOrder.id == group_id)
        .with_for_update()
    )

    if group is None:
        fail("Group not found", 404)

    member = db.get(
        GroupMember, (group.id, user.id)
    )

    if member is None:
        fail("Group not found", 404)

    return group


def get_members(db, group):

    return db.scalars(
        select(GroupMember)
        .where(GroupMember.group_id == group.id)
        .order_by(GroupMember.joined_at)
    ).all()


def get_items(db, group):

    return db.scalars(
        select(GroupItem)
        .where(GroupItem.group_id == group.id)
    ).all()


def lock_profiles(db, group):

    ids = [member.user_id for member in get_members(db, group)]

    profiles = db.scalars(
        select(User)
        .where(User.id.in_(ids))
        .order_by(User.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).all()

    return {profile.id: profile for profile in profiles}


def group_totals(db, proposed, group, profiles):

    host = profiles[group.host_id]

    if host.city.casefold() != group.city.casefold():
        fail("Host city has changed")

    subtotal = Decimal("0.00")
    restaurants = set()

    member_subtotals = {}
    member_restaurants = {}
    combined_quantities = {}

    if len(proposed) > 40:
        fail("Group item limit reached")

    for (user_id, dish_id), quantity in proposed.items():

        owner = profiles[user_id]
        dish = db.get(Dish, dish_id)

        if dish is None:
            fail("Dish not found")

        if owner.city.casefold() != group.city.casefold():
            fail("Participant city does not match group")

        if dish.restaurant.city.casefold() != group.city.casefold():
            fail("Restaurant outside group city")

        for profile in (owner, host):

            allowed, reason = validate_dish(profile, dish)

            if not allowed:
                fail("Group safety validation: " + str(reason))

        combined_quantities[dish_id] = (
            combined_quantities.get(dish_id, 0) + quantity
        )

        if combined_quantities[dish_id] > 20:
            fail("Maximum combined quantity per dish is 20")

        cost = dish.price * quantity
        subtotal += cost
        restaurants.add(dish.restaurant_id)

        member_subtotals[user_id] = (
            member_subtotals.get(user_id, Decimal("0.00"))
            + cost
        )

        member_restaurants.setdefault(
            user_id, set()
        ).add(dish.restaurant_id)

    for user_id, cost in member_subtotals.items():

        total = calculate_total(
            cost, member_restaurants[user_id]
        )

        if total > profiles[user_id].budget:
            fail("Participant budget exceeded")

    total = calculate_total(subtotal, restaurants)

    if total > min(group.budget, host.budget):
        fail("Shared budget exceeded including delivery")

    return combined_quantities


def group_view(db, group, user):

    members = get_members(db, group)

    names = {
        member.user_id: member.display_name
        for member in members
    }

    items = []
    subtotal = Decimal("0.00")
    restaurants = set()

    for item in get_items(db, group):

        dish = db.get(Dish, item.dish_id)
        cost = dish.price * item.quantity

        subtotal += cost
        restaurants.add(dish.restaurant_id)

        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "quantity": item.quantity,
            "member_name": names[item.user_id],
            "is_mine": item.user_id == user.id,
            "unit_price": float(dish.price),
            "total_price": float(cost)
        })

    total = calculate_total(subtotal, restaurants)

    status = "OPEN"

    if group.transferred:
        status = "TRANSFERRED"
    elif group.expires_at <= datetime.now(timezone.utc):
        status = "EXPIRED"

    return {
        "group_id": str(group.id),
        "name": group.name,
        "city": group.city,
        "is_host": group.host_id == user.id,
        "status": status,
        "expires_at": group.expires_at.isoformat(),
        "members": [
            {
                "name": member.display_name,
                "is_host": member.user_id == group.host_id,
                "is_me": member.user_id == user.id
            }
            for member in members
        ],
        "items": items,
        "subtotal": float(subtotal),
        "delivery_fee": float(
            calculate_delivery_fee(restaurants)
        ),
        "total": float(total),
        "budget": float(group.budget),
        "remaining_budget": float(group.budget - total)
    }


@router.post("")
def create_group(
    request: CreateGroup,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    user = db.scalar(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if request.budget > user.budget:
        fail("Group budget cannot exceed host profile budget")

    code = generate_token()

    group = GroupOrder(
        name=clean_name(request.name),
        host_id=user.id,
        invite_hash=hash_token(code),
        city=user.city,
        budget=request.budget,
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(hours=2)
        )
    )

    db.add(group)
    db.flush()

    db.add(GroupMember(
        group_id=group.id,
        user_id=user.id,
        display_name=clean_name(request.display_name)
    ))

    db.commit()

    result = group_view(db, group, user)
    result["invite_code"] = code

    return result


@router.post("/join")
def join_group(
    request: JoinGroup,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    group = db.scalar(
        select(GroupOrder)
        .where(
            GroupOrder.invite_hash ==
            hash_token(request.invite_code)
        )
        .with_for_update()
    )

    if group is None:
        fail("Invalid invitation", 404)

    ensure_open(group)

    user = db.scalar(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if user.city.casefold() != group.city.casefold():
        fail("Choose the same delivery city as the host")

    existing = db.get(
        GroupMember, (group.id, user.id)
    )

    if existing is None:

        if len(get_members(db, group)) >= 10:
            fail("Group is full")

        db.add(GroupMember(
            group_id=group.id,
            user_id=user.id,
            display_name=clean_name(request.display_name)
        ))

    db.commit()

    return group_view(db, group, user)


@router.get("/{group_id}")
def view_group(
    group_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    group = lock_group(db, group_id, user)
    return group_view(db, group, user)


@router.get("/{group_id}/catalog")
def group_catalog(
    group_id: UUID,
    query: str = Query(default="", max_length=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    group = lock_group(db, group_id, user)
    ensure_open(group)

    profiles = lock_profiles(db, group)
    user = profiles[user.id]
    host = profiles[group.host_id]

    if (
        user.city.casefold() != group.city.casefold()
        or host.city.casefold() != group.city.casefold()
    ):
        fail("Delivery city does not match group")

    restaurants = search_restaurants(
        db, user,
        query=query.strip() or None,
        limit=20
    )

    results = []

    for restaurant in restaurants:

        eligible = []

        for item in restaurant["matching_dishes"]:

            dish = db.get(Dish, item["dish_id"])
            allowed, reason = validate_dish(host, dish)

            if (
                allowed and
                item["total_with_delivery"]
                <= float(min(group.budget, host.budget))
            ):
                eligible.append(item)

        if eligible:

            results.append({
                "restaurant_id": restaurant["restaurant_id"],
                "name": restaurant["name"],
                "matching_dishes": eligible
            })

    return {"restaurants": results}


@router.put("/{group_id}/items")
def set_group_item(
    group_id: UUID,
    request: GroupItemRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    group = lock_group(db, group_id, user)
    ensure_open(group)

    profiles = lock_profiles(db, group)

    items = get_items(db, group)

    proposed = {
        (item.user_id, item.dish_id): item.quantity
        for item in items
    }

    key = (user.id, request.dish_id)

    existing = db.get(
        GroupItem,
        (group.id, user.id, request.dish_id)
    )

    if request.quantity == 0:

        if existing is not None:
            db.delete(existing)

    else:

        proposed[key] = request.quantity

        group_totals(
            db, proposed, group, profiles
        )

        if existing is not None:

            existing.quantity = request.quantity

        else:

            db.add(GroupItem(
                group_id=group.id,
                user_id=user.id,
                dish_id=request.dish_id,
                quantity=request.quantity
            ))

    db.commit()

    return group_view(db, group, user)


@router.post("/{group_id}/transfer")
def transfer_group(
    group_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):

    group = lock_group(db, group_id, user)

    if group.host_id != user.id:
        fail("Only the host can transfer the group cart", 403)

    ensure_open(group)

    profiles = lock_profiles(db, group)
    host = profiles[group.host_id]

    proposed = {
        (item.user_id, item.dish_id): item.quantity
        for item in get_items(db, group)
    }

    if not proposed:
        fail("Group cart is empty")

    quantities = group_totals(
        db, proposed, group, profiles
    )

    cart = get_cart(db, host)

    if cart is not None and cart.items:
        fail(
            "Empty your personal cart before transferring the group order",
            409
        )

    if cart is None:
        cart = Cart(user_id=host.id)
        db.add(cart)
        db.flush()

    for dish_id, quantity in quantities.items():

        db.add(CartItem(
            cart_id=cart.id,
            dish_id=dish_id,
            quantity=quantity
        ))

    db.execute(
        update(OrderConfirmation)
        .where(
            OrderConfirmation.user_id == host.id,
            OrderConfirmation.used.is_(False)
        )
        .values(used=True)
    )

    group.transferred = True

    db.commit()

    return {
        "message": "Group transferred. Review and confirm your order in the personal cart.",
        "group_id": str(group.id),
        "requires_confirmation": True
    }
