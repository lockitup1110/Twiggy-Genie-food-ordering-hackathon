import secrets
import httpx

BASE_URL = "http://127.0.0.1:8000"


def main():

    email = f"test-{secrets.token_hex(6)}@example.com"
    password = secrets.token_urlsafe(16)

    with httpx.Client(
        base_url=BASE_URL,
        timeout=60
    ) as client:

        response = client.post(
            "/api/auth/register",
            json={
                "email": email,
                "password": password,
                "address": "Test address, Bengaluru",
                "city": "Bengaluru",
                "diet": "veg",
                "allergens": ["peanut"],
                "budget": 500
            }
        )

        assert response.status_code == 201, response.status_code

        registered = response.json()
        old_token = registered["token"]

        headers = {
            "Authorization": f"Bearer {old_token}"
        }

        print("PASS: Account registration")

        response = client.get(
            "/api/auth/profile",
            headers=headers
        )

        assert response.status_code == 200
        assert response.json()["address"] == "Test address, Bengaluru"
        assert response.json()["diet"] == "veg"

        print("PASS: Authenticated profile retrieval")

        response = client.post(
            "/api/cart/add",
            headers=headers,
            json={
                "dish_id": "D2118",
                "quantity": 1
            }
        )

        assert response.status_code == 200
        assert "error" not in response.json()

        response = client.get(
            "/api/cart",
            headers=headers
        )

        old_cart = response.json()

        assert old_cart["total_items"] == 1

        print("PASS: Registered user cart")

        response = client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": "incorrect-password"
            }
        )

        assert response.status_code == 401

        print("PASS: Invalid password rejected")

        response = client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": password
            }
        )

        assert response.status_code == 200

        new_token = response.json()["token"]

        assert new_token != old_token

        new_headers = {
            "Authorization": f"Bearer {new_token}"
        }

        print("PASS: Account login and token rotation")

        response = client.get(
            "/api/cart",
            headers=new_headers
        )

        new_cart = response.json()

        assert new_cart["cart_id"] == old_cart["cart_id"]
        assert new_cart["items"] == old_cart["items"]

        print("PASS: Cart persists across login")

        response = client.get(
            "/api/auth/profile",
            headers=headers
        )

        assert response.status_code == 401

        print("PASS: Old token rejected")

        response = client.post(
            "/api/auth/logout",
            headers=new_headers
        )

        assert response.status_code == 200

        response = client.get(
            "/api/auth/profile",
            headers=new_headers
        )

        assert response.status_code == 401

        print("PASS: Logout invalidates token")

    print()
    print("ALL ACCOUNT TESTS PASSED")


if __name__ == "__main__":
    main()