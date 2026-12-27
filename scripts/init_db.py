from backend.app import group_models
from backend.app.database import Base, engine

from backend.app.models import (
    Restaurant,
    Dish,
    User,
    Cart,
    CartItem,
    OrderConfirmation,
    Order,
    OrderItem
)

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")