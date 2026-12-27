import httpx

from sqlalchemy import select
from backend.app.database import SessionLocal
from backend.app.models import Dish, Restaurant

with SessionLocal() as db:

    dishes = db.scalars(
        select(Dish)
        .join(Restaurant)
        .where(
            Restaurant.city.ilike("Bengaluru"),
            Restaurant.is_open.is_(True),
            Dish.price < 1000
        )
    ).all()

    allergic = next(
        d for d in dishes
        if d.veg_type == "veg" and d.allergens
    )

    allergen_dish = allergic.id
    allergen = allergic.allergens[0]

    nonveg_dish = next(
        d.id for d in dishes
        if d.veg_type in ("egg", "nonveg")
    )

with httpx.Client(
    base_url="http://127.0.0.1:8000",
    timeout=60
) as client:

    def user(diet="veg", allergens=None):
        r = client.post("/api/eval/token", json={
            "city": "Bengaluru",
            "diet": diet,
            "allergens": allergens or [],
            "budget": 1500
        })
        r.raise_for_status()
        return {
            "Authorization": "Bearer " + r.json()["token"]
        }

    def check(host, friend, dish_id, label):

        r = client.post("/api/groups", headers=host, json={
            "name": "Safety Regression",
            "display_name": "Host",
            "budget": 1500
        })
        r.raise_for_status()
        group = r.json()

        r = client.post("/api/groups/join", headers=friend, json={
            "invite_code": group["invite_code"],
            "display_name": "Friend"
        })
        r.raise_for_status()

        path = "/api/groups/" + group["group_id"]

        r = client.put(path + "/items", headers=friend, json={
            "dish_id": dish_id,
            "quantity": 1
        })

        assert r.status_code == 400, r.text
        assert "safety" in r.json()["detail"].lower()

        r = client.get(path, headers=host)
        r.raise_for_status()

        assert not r.json()["items"]

        print("PASS:", label)

    check(
        user(allergens=[allergen]),
        user(),
        allergen_dish,
        "Host allergen restriction enforced"
    )

    check(
        user(),
        user(allergens=[allergen]),
        allergen_dish,
        "Participant allergen restriction enforced"
    )

    check(
        user(),
        user(diet="nonveg"),
        nonveg_dish,
        "Host dietary restriction enforced"
    )

print("ALL GROUP SAFETY CHECKS PASSED")
