import asyncio

from scripts.test_security import generate_token

from backend.app.mcp_client import (
    connect_mcp,
    execute_tool
)


async def main():

    token = await generate_token(1500)

    async with connect_mcp(token) as session:

        async def call(name, arguments=None):

            return await execute_tool(
                session,
                name,
                arguments or {}
            )

        # Verify combined search filters
        result = await call(
            "search_restaurants",
            {
                "min_rating": 4.0,
                "min_dish_rating": 4.0,
                "veg_type": "veg",
                "max_total": 500,
                "limit": 5
            }
        )

        assert "error" not in result, result

        count = 0

        for restaurant in result["restaurants"]:

            assert restaurant["rating"] >= 4.0

            for dish in restaurant["matching_dishes"]:

                assert dish["rating"] >= 4.0
                assert dish["veg_type"] == "veg"
                assert "peanut" not in dish["allergens"]
                assert dish["total_with_delivery"] <= 500

                count += 1

        assert count > 0

        print("PASS: Combined commerce search filters")

        menu = await call(
            "get_menu",
            {"restaurant_id": "R085"}
        )

        original = next(
            dish for dish in menu["dishes"]
            if dish["dish_id"] == "D2118"
        )

        replacement = next(
            dish for dish in menu["dishes"]
            if dish["dish_id"] != original["dish_id"]
        )

        original_id = original["dish_id"]
        replacement_id = replacement["dish_id"]

        result = await call(
            "add_to_cart",
            {
                "dish_id": original_id,
                "quantity": 1
            }
        )

        assert "error" not in result, result

        print("PASS: Original item added")

        result = await call(
            "add_to_cart",
            {
                "dish_id": original_id,
                "quantity": 2,
                "set_quantity": True
            }
        )

        assert "error" not in result, result

        assert result["cart"]["items"][0]["quantity"] == 2

        print("PASS: Quantity set to two")

        preview = await call("preview_order")

        assert "error" not in preview, preview

        result = await call(
            "add_to_cart",
            {
                "dish_id": replacement_id,
                "replace_dish_id": original_id
            }
        )

        assert "error" not in result, result

        items = result["cart"]["items"]

        assert len(items) == 1
        assert items[0]["dish_id"] == replacement_id
        assert items[0]["quantity"] == 2

        print("PASS: Atomic replacement preserves quantity")

        result = await call(
            "place_order",
            {
                "confirmation_id": preview["confirmation_id"],
                "confirmed": True
            }
        )

        assert "error" in result, result

        print("PASS: Old preview rejected after swap")

        result = await call(
            "add_to_cart",
            {
                "dish_id": "D0002",
                "replace_dish_id": replacement_id
            }
        )

        assert "error" in result, result

        cart = await call("view_cart")

        assert cart["items"][0]["dish_id"] == replacement_id
        assert cart["items"][0]["quantity"] == 2

        print("PASS: Unsafe replacement leaves cart unchanged")

        result = await call(
            "add_to_cart",
            {
                "dish_id": replacement_id,
                "quantity": 0,
                "set_quantity": True
            }
        )

        assert "error" not in result, result
        assert result["cart"]["total_items"] == 0

        print("PASS: Cart item removal")

    print()
    print("ALL COMMERCE AND CART UPDATE CHECKS PASSED")


if __name__ == "__main__":
    asyncio.run(main())