import httpx

BASE = "http://127.0.0.1:8000"

with httpx.Client(base_url=BASE, timeout=60) as client:

    def create_user(city="Bengaluru", budget=1500):

        response = client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": [],
                "city": city,
                "budget": budget
            }
        )

        response.raise_for_status()

        return {
            "Authorization": "Bearer " + response.json()["token"]
        }

    def request(method, path, headers, body=None, expected=200):

        response = client.request(
            method,
            path,
            headers=headers,
            json=body
        )

        assert response.status_code == expected, (
            path, response.status_code, response.text
        )

        return response.json()

    host = create_user()
    friend = create_user(budget=600)
    outsider = create_user()
    wrong_city = create_user(city="Mumbai")

    group = request("POST", "/api/groups", host, {
        "name": "Automated Group Test",
        "display_name": "Host",
        "budget": 1000
    })

    assert group["name"] == "Automated Group Test"
    assert group["is_host"]
    print("PASS: Group creation and custom name")

    gid = group["group_id"]
    path = "/api/groups/" + gid
    code = group["invite_code"]

    request("GET", path, outsider, expected=404)
    print("PASS: Unauthorized group access rejected")

    request("POST", "/api/groups/join", wrong_city, {
        "invite_code": code,
        "display_name": "Wrong city"
    }, expected=400)

    print("PASS: Wrong-city participant rejected")

    joined = request("POST", "/api/groups/join", friend, {
        "invite_code": code,
        "display_name": "Friend"
    })

    assert len(joined["members"]) == 2
    assert not joined["is_host"]
    print("PASS: Shared invitation and new member")

    host_item = "D0011"
    friend_item = "D0007"

    request("PUT", path + "/items", host, {
        "dish_id": host_item,
        "quantity": 1
    })

    shared = request("PUT", path + "/items", friend, {
        "dish_id": friend_item,
        "quantity": 1
    })

    assert len(shared["items"]) == 2
    assert shared["total"] == 659

    print("PASS: Shared cart and delivery pricing")

    request("PUT", path + "/items", host, {
        "dish_id": host_item,
        "quantity": 2
    }, expected=400)

    unchanged = request("GET", path, host)

    assert unchanged["total"] == 659
    print("PASS: Over-budget group update rejected")

    request("PUT", path + "/items", friend, {
        "dish_id": host_item,
        "quantity": 0
    })

    unchanged = request("GET", path, host)

    assert len(unchanged["items"]) == 2
    assert unchanged["total"] == 659

    print("PASS: Friend cannot delete host item")

    request("POST", path + "/transfer", friend, expected=403)

    print("PASS: Unauthorized checkout rejected")

    result = request("POST", path + "/transfer", host)

    assert result["requires_confirmation"]

    cart = request("GET", "/api/cart", host)

    assert cart["total"] == 659
    assert cart["total_items"] == 2

    print("PASS: Atomic transfer to host cart")

    request("POST", path + "/transfer", host, expected=409)

    print("PASS: Duplicate checkout transfer rejected")

    request("PUT", path + "/items", friend, {
        "dish_id": friend_item,
        "quantity": 2
    }, expected=409)

    print("PASS: Transferred group cannot be edited")

    preview = request("POST", "/api/orders/preview", host)

    assert preview["total"] == 659
    print("PASS: Existing order preview integration")

    placement = request("POST", "/api/orders/place", host, {
        "confirmation_id": preview["confirmation_id"],
        "confirmed": False
    })

    assert "error" in placement
    print("PASS: Unconfirmed group order rejected")

    order = request("POST", "/api/orders/place", host, {
        "confirmation_id": preview["confirmation_id"],
        "confirmed": True
    })

    assert order["status"] == "PLACED"
    assert order["total"] == 659

    print("PASS: Confirmed simulated group order placed")

    print("\nALL 14 GROUP ORDERING CHECKS PASSED")
