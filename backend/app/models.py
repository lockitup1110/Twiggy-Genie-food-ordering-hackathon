import uuid
from sqlalchemy import UniqueConstraint
from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID


from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    Text,
    Numeric,
    ForeignKey,
    CheckConstraint
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from backend.app.database import Base


# ==========================================
# RESTAURANT MODEL
# ==========================================

class Restaurant(Base):

    __tablename__ = "restaurants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False, index=True)
    cuisine = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=False)

    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)

    rating = Column(Float, nullable=False)
    open_hours = Column(String, nullable=False)
    is_open = Column(Boolean, nullable=False)
    price_band = Column(Integer, nullable=False)

    # One restaurant can have many dishes
    dishes = relationship(
        "Dish",
        back_populates="restaurant"
    )


# ==========================================
# DISH MODEL
# ==========================================

class Dish(Base):

    __tablename__ = "dishes"

    id = Column(String, primary_key=True)

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True
    )

    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False, index=True)
    jain_friendly = Column(Boolean, nullable=False)
    spice_level = Column(Integer, nullable=False)

    allergens = Column(
        JSONB,
        nullable=False,
        default=list
    )

    price = Column(Numeric(10, 2), nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=False)

    # Each dish belongs to one restaurant
    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )

    # Database-level validation
    __table_args__ = (
        CheckConstraint(
            "price >= 0",
            name="valid_dish_price"
        ),
        CheckConstraint(
            "prep_minutes >= 0",
            name="valid_prep_time"
        ),
        CheckConstraint(
            "veg_type IN ('veg', 'egg', 'nonveg')",
            name="valid_veg_type"
        ),
    )

    # ==========================================
# USER MODEL
# ==========================================

class User(Base):

    __tablename__ = "users"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    diet = Column(String, nullable=False)

    allergens = Column(
        JSONB,
        nullable=False,
        default=list
    )

    city = Column(String, nullable=False)

    budget = Column(Numeric(10, 2), nullable=False)

    token_hash = Column(
        String(64),
        nullable=False,
        unique=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "diet IN ('veg', 'jain', 'eggetarian', 'nonveg')",
            name="valid_user_diet"
        ),
        CheckConstraint(
            "budget > 0",
            name="valid_user_budget"
        ),
    )

    # CART MODEL

class Cart(Base):
    __tablename__ = "carts"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    items = relationship(
        "CartItem",
        back_populates="cart",
        cascade="all, delete-orphan"
    )


# CART ITEM MODEL

class CartItem(Base):
    __tablename__ = "cart_items"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    cart_id = Column(
        UUID(as_uuid=True),
        ForeignKey("carts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False,
        default=1
    )

    cart = relationship(
        "Cart",
        back_populates="items"
    )

    dish = relationship("Dish")

    __table_args__ = (
        UniqueConstraint(
            "cart_id",
            "dish_id",
            name="unique_cart_dish"
        ),
        CheckConstraint(
            "quantity > 0",
            name="positive_cart_quantity"
        ),
    )

# ORDER CONFIRMATION MODEL

class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    cart_snapshot = Column(
        JSONB,
        nullable=False
    )

    subtotal = Column(
        Numeric(10, 2),
        nullable=False
    )

    delivery_fee = Column(
        Numeric(10, 2),
        nullable=False
    )

    total = Column(
        Numeric(10, 2),
        nullable=False
    )

    eta_minutes = Column(
        Integer,
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    used = Column(
        Boolean,
        nullable=False,
        default=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

# ORDER MODEL

class Order(Base):
    __tablename__ = "orders"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    confirmation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("order_confirmations.id"),
        nullable=False,
        unique=True
    )

    status = Column(
        String,
        nullable=False,
        default="PLACED"
    )

    subtotal = Column(
        Numeric(10, 2),
        nullable=False
    )

    delivery_fee = Column(
        Numeric(10, 2),
        nullable=False
    )

    total = Column(
        Numeric(10, 2),
        nullable=False
    )

    eta_minutes = Column(
        Integer,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    cancelled_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('PLACED', 'ACCEPTED', "
            "'PREPARING', 'OUT_FOR_DELIVERY', "
            "'DELIVERED', 'CANCELLED')",
            name="valid_order_status"
        ),
    )

# ORDER ITEM MODEL

class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        nullable=False
    )

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    dish_name = Column(
        String,
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False
    )

    unit_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    total_price = Column(
        Numeric(10, 2),
        nullable=False
    )

    order = relationship(
        "Order",
        back_populates="items"
    )

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="positive_order_quantity"
        ),
        CheckConstraint(
            "unit_price >= 0 AND total_price >= 0",
            name="valid_order_item_prices"
        ),
    )

    # ==========================================
# REGISTERED USER ACCOUNT MODEL
# ==========================================

class UserAccount(Base):

    __tablename__ = "user_accounts"

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    name = Column(
        String(100),
        nullable=True
    )

    email = Column(
        String(254),
        unique=True,
        nullable=False
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    address = Column(
        Text,
        nullable=False
    )

    user = relationship("User")