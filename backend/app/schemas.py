from typing import Literal
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, Field, field_validator


# Supported dietary preferences
DietType = Literal[
    "veg",
    "jain",
    "eggetarian",
    "nonveg"
]


# User profile received from evaluator
class EvalTokenRequest(BaseModel):

    diet: DietType
    allergens: list[str]
    city: str = Field(min_length=1)
    budget: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    @field_validator("city")
    @classmethod
    def validate_city(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("City cannot be empty")

        return value

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):

        return sorted({
            value.strip().lower()
            for value in values
            if value.strip()
        })


# Exact response required by hackathon
class EvalTokenResponse(BaseModel):

    token: str

# CART REQUEST SCHEMA

class AddToCartRequest(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1, le=20)

class AddToCartRequest(BaseModel):
    dish_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1, le=20)
    
class PlaceOrderRequest(BaseModel):
    confirmation_id: UUID
    confirmed: bool = False
    high_value_confirmed: bool = False


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=2000
    )