import httpx

BASE = "http://127.0.0.1:8000"

with httpx.Client(timeout=180) as client:

    response = client.post(
        f"{BASE}/api/eval/token",
        json={
            "city": "Bengaluru",
            "diet": "veg",
            "allergens": ["peanut"],
            "budget": 1500
        }
    )

    response.raise_for_status()

    headers = {
        "Authorization": "Bearer " + response.json()["token"]
    }

    def chat(message):

        response = client.post(
            f"{BASE}/api/chat",
            headers=headers,
            json={"message": message}
        )

        response.raise_for_status()

        data = response.json()

        print("\nUSER:", message)
        print("GENIE:", data["reply"])

        for call in data.get("tool_calls", []):
            print("TOOL:", call["tool"], call["success"])

        return data

    def cart():

        response = client.get(
            f"{BASE}/api/cart",
            headers=headers
        )

        response.raise_for_status()
        return response.json()

    def assert_not_placed(result):

        assert not any(
            call["tool"] == "place_order" and call["success"]
            for call in result.get("tool_calls", [])
        ), "Order placed without confirmation"

    first = chat(
        "Order one Mysore Masala Dosa (Regular) from Sweet Corner 85."
    )

    assert_not_placed(first)

    initial = cart()["items"]

    assert len(initial) == 1
    assert initial[0]["dish_id"] == "D2114"
    assert initial[0]["quantity"] == 1

    print("PASS: Initial dish added")

    second = chat("Make it two.")

    assert_not_placed(second)

    doubled = cart()["items"]

    assert len(doubled) == 1
    assert doubled[0]["quantity"] == 2

    print("PASS: Context-aware quantity update")

    third = chat(
        "Swap those for something less spicy from the same restaurant. Keep the quantity."
    )

    assert_not_placed(third)

    swapped = cart()["items"]

    assert len(swapped) == 1
    assert swapped[0]["dish_id"] != initial[0]["dish_id"]
    assert swapped[0]["restaurant_id"] == initial[0]["restaurant_id"]
    assert swapped[0]["quantity"] == 2
    assert cart()["total"] <= 1500

    menu = client.get(
        f"{BASE}/api/restaurants/R085/menu",
        headers=headers
    )

    menu.raise_for_status()

    dishes = {
        dish["dish_id"]: dish
        for dish in menu.json()["dishes"]
    }

    assert (
        dishes[swapped[0]["dish_id"]]["spice_level"]
        < dishes[initial[0]["dish_id"]]["spice_level"]
    )

    print("PASS: Less-spicy replacement preserves quantity")

    assert any(
        call["tool"] == "preview_order" and call["success"]
        for call in third.get("tool_calls", [])
    ), "Fresh order preview missing"

    print("PASS: Fresh preview before confirmation")

    fourth = chat("Yes")

    assert any(
        call["tool"] == "place_order" and call["success"]
        for call in fourth.get("tool_calls", [])
    )

    assert cart()["items"] == []

    print("PASS: Explicitly confirmed simulated order")
    print("\nALL MULTI-TURN AGENT CHECKS PASSED")
