import asyncio
import json
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

BASE_URL = "http://127.0.0.1:8000"
MCP_URL = f"{BASE_URL}/mcp"

async def generate_token():

    async with httpx.AsyncClient() as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()

        return response.json()["token"]

# Helper function to execute MCP tools
async def call_tool(session, name, arguments=None):

    result = await session.call_tool(
        name,
        arguments=arguments or {}
    )

    if result.isError:
        raise RuntimeError(str(result.content))

    if result.structuredContent is not None:
        data = result.structuredContent
    else:
        data = json.loads(result.content[0].text)

    print(f"\n--- {name} ---")
    print(json.dumps(data, indent=2))

    return data

async def main():

    token = await generate_token()

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers
    ) as (read, write, _):

        async with ClientSession(read, write) as session:

            await session.initialize()

            # TEST 1: Tool discovery
            tools = await session.list_tools()

            expected_tools = {
                "search_restaurants",
                "get_menu",
                "add_to_cart",
                "view_cart",
                "preview_order",
                "place_order",
                "track_order",
                "cancel_order"
            }

            assert {
                tool.name for tool in tools.tools
            } == expected_tools

            # TEST 2: Search restaurants
            restaurants = await call_tool(
                session,
                "search_restaurants",
                {"cuisine": "South Indian"}
            )

            assert restaurants["restaurants"]

            # TEST 3: Get menu
            menu = await call_tool(
                session,
                "get_menu",
                {"restaurant_id": "R001"}
            )

            assert any(
                dish["dish_id"] == "D0011"
                for dish in menu["dishes"]
            )

            # TEST 4: Reject non-vegetarian food
            unsafe = await call_tool(
                session,
                "add_to_cart",
                {"dish_id": "D0002", "quantity": 1}
            )

            assert "error" in unsafe

            # TEST 5: Add eligible food
            added = await call_tool(
                session,
                "add_to_cart",
                {"dish_id": "D0011", "quantity": 1}
            )

            assert "error" not in added

            # TEST 6: View cart
            cart = await call_tool(session, "view_cart")

            assert cart["subtotal"] == 343
            assert cart["total_items"] == 1

            # TEST 7: Preview order
            preview = await call_tool(
                session,
                "preview_order"
            )

            assert preview["total"] == 373

            confirmation_id = preview["confirmation_id"]

            # TEST 8: Reject unconfirmed placement
            rejected = await call_tool(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": False
                }
            )

            assert "error" in rejected

            # TEST 9: Simulate explicit approval
            placed = await call_tool(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True
                }
            )

            assert placed["status"] == "PLACED"

            order_id = placed["order_id"]

            # TEST 10: Track order
            tracked = await call_tool(
                session,
                "track_order",
                {"order_id": order_id}
            )

            assert tracked["order_id"] == order_id

            # TEST 11: Cancel order
            cancelled = await call_tool(
                session,
                "cancel_order",
                {"order_id": order_id}
            )

            assert cancelled["status"] == "CANCELLED"

            # TEST 12: Verify cancellation
            tracked = await call_tool(
                session,
                "track_order",
                {"order_id": order_id}
            )

            assert tracked["status"] == "CANCELLED"

            # TEST 13: Reject duplicate placement
            duplicate = await call_tool(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True
                }
            )

            assert "error" in duplicate

            # TEST 14: Verify empty cart
            cart = await call_tool(session, "view_cart")

            assert cart["total_items"] == 0

            print("\n" + "=" * 45)
            print("ALL 14 MCP WORKFLOW TESTS PASSED")
            print("=" * 45)

if __name__ == "__main__":
    asyncio.run(main())