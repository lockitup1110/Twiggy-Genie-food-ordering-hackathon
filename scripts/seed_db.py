import json
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from backend.app.database import SessionLocal
from backend.app.models import Restaurant, Dish


# Locate the dataset folder
DATA_DIR = Path(__file__).resolve().parents[1] / "data"


# Load JSON data
def load_json(filename):

    with open(DATA_DIR / filename, encoding="utf-8") as file:
        return json.load(file)


# Validate dataset before insertion
def validate_data(restaurants, dishes):

    restaurant_ids = {r["id"] for r in restaurants}
    dish_ids = {d["id"] for d in dishes}

    if len(restaurant_ids) != len(restaurants):
        raise ValueError("Duplicate restaurant IDs found")

    if len(dish_ids) != len(dishes):
        raise ValueError("Duplicate dish IDs found")

    for dish in dishes:

        if dish["restaurant_id"] not in restaurant_ids:
            raise ValueError(
                f"Invalid restaurant ID for {dish['id']}"
            )

        if dish["veg_type"] not in {"veg", "egg", "nonveg"}:
            raise ValueError("Invalid food type")

        if not isinstance(dish["allergens"], list):
            raise ValueError("Invalid allergen format")

        if dish["price"] < 0 or dish["prep_minutes"] < 0:
            raise ValueError("Invalid price or preparation time")

    print("Dataset validation successful!")


# Main seeding function
def seed_db():

    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    print(f"Loaded {len(restaurants)} restaurants")
    print(f"Loaded {len(dishes)} dishes")

    validate_data(restaurants, dishes)

    with SessionLocal() as db:

        try:

            # Insert restaurants first
            restaurant_stmt = insert(Restaurant).values(restaurants)

            restaurant_stmt = restaurant_stmt.on_conflict_do_nothing(
                index_elements=["id"]
            )

            db.execute(restaurant_stmt)

            print("Restaurants processed successfully!")

            # Insert dishes in batches
            batch_size = 500

            for i in range(0, len(dishes), batch_size):

                batch = dishes[i:i + batch_size]

                dish_stmt = insert(Dish).values(batch)

                dish_stmt = dish_stmt.on_conflict_do_nothing(
                    index_elements=["id"]
                )

                db.execute(dish_stmt)

                print(f"Processed {i + len(batch)}/{len(dishes)} dishes")

            # Save all changes
            db.commit()

            print("Database seeding successful!")

        except Exception:

            db.rollback()
            raise

        # Verify database counts
        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        print("\nFinal database counts:")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")
        print(f"Total records: {restaurant_count + dish_count}")


if __name__ == "__main__":
    seed_db()