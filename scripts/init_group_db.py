from sqlalchemy import inspect, text

from backend.app.database import Base, engine
from backend.app import models
from backend.app.group_models import (
    GroupOrder,
    GroupMember,
    GroupItem
)

Base.metadata.create_all(
    bind=engine,
    tables=[
        GroupOrder.__table__,
        GroupMember.__table__,
        GroupItem.__table__
    ]
)

with engine.begin() as connection:
    connection.execute(text(
        "ALTER TABLE group_orders "
        "ADD COLUMN IF NOT EXISTS name VARCHAR(100) "
        "NOT NULL DEFAULT 'Group order'"
    ))

existing = set(inspect(engine).get_table_names())

for table in ("group_orders", "group_members", "group_items"):
    assert table in existing
    print("PASS:", table)

print("ALL GROUP DATABASE TABLES CREATED")
