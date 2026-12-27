import uuid

from sqlalchemy import (
    Column, String, ForeignKey, ForeignKeyConstraint,
    Numeric, Integer, DateTime, Boolean, CheckConstraint,
    func
)
from sqlalchemy.dialects.postgresql import UUID

from backend.app.database import Base


class GroupOrder(Base):

    __tablename__ = "group_orders"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    host_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    invite_hash = Column(
        String(64),
        unique=True,
        nullable=False
    )

    name = Column(String(100), nullable=False, default='Group order')
    city = Column(String, nullable=False)

    budget = Column(Numeric(10, 2), nullable=False)

    transferred = Column(
        Boolean,
        nullable=False,
        default=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        CheckConstraint(
            "budget > 0",
            name="positive_group_budget"
        ),
    )


class GroupMember(Base):

    __tablename__ = "group_members"

    group_id = Column(
        UUID(as_uuid=True),
        ForeignKey("group_orders.id", ondelete="CASCADE"),
        primary_key=True
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True
    )

    display_name = Column(
        String(60),
        nullable=False
    )

    joined_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )


class GroupItem(Base):

    __tablename__ = "group_items"

    group_id = Column(
        UUID(as_uuid=True),
        primary_key=True
    )

    user_id = Column(
        UUID(as_uuid=True),
        primary_key=True
    )

    dish_id = Column(
        String,
        ForeignKey("dishes.id"),
        primary_key=True
    )

    quantity = Column(
        Integer,
        nullable=False,
        default=1
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["group_id", "user_id"],
            ["group_members.group_id", "group_members.user_id"],
            ondelete="CASCADE"
        ),
        CheckConstraint(
            "quantity >= 1 AND quantity <= 20",
            name="valid_group_item_quantity"
        ),
    )
