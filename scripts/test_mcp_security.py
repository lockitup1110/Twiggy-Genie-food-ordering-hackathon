import asyncio
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from scripts.test_mcp_workflow import (
    generate_token,
    call_tool,
    MCP_URL
)


async def main():

    # TEST 1: Missing and invalid tokens
    async with httpx.AsyncClient() as client:

        response = await client.get(MCP_URL.rstrip("/") + "/")
        assert response.status_code == 401

        print("PASS: Missing token rejected")

        response = await client.get(
            MCP_URL.rstrip("/") + "/",
            headers={
                "Authorization": "Bearer invalid-test-token"
            }
        )

        assert response.status_code == 401

        print("PASS: Invalid token rejected")

    # Create two independent users
    token_a = await generate_token()
    token_b = await generate_token()

    assert token_a != token_b

    # User A creates an order
    async with streamablehttp_client(
        MCP_URL,
        headers={"Authorization": f"Bearer {token_a}"}
    ) as (read, write, _):

        async with ClientSession(read, write) as session:

            await session.initialize()

            added = await call_tool(
                session,
                "add_to_cart",
                {"dish_id": "D0011", "quantity": 1}
            )

            assert "error" not in added

            preview = await call_tool(
                session, "preview_order"
            )

            confirmation_id = preview["confirmation_id"]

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

            # Leave another item in User A's cart
            added = await call_tool(
                session,
                "add_to_cart",
                {"dish_id": "D0011", "quantity": 1}
            )

            assert "error" not in added

    # User B attempts to access User A's data
    async with streamablehttp_client(
        MCP_URL,
        headers={"Authorization": f"Bearer {token_b}"}
    ) as (read, write, _):

        async with ClientSession(read, write) as session:

            await session.initialize()

            cart = await call_tool(session, "view_cart")

            assert cart["total_items"] == 0

            print("PASS: Cart isolation")

            tracked = await call_tool(
                session,
                "track_order",
                {"order_id": order_id}
            )

            assert tracked.get("error") == "Order not found"

            print("PASS: Cross-user tracking blocked")

            cancelled = await call_tool(
                session,
                "cancel_order",
                {"order_id": order_id}
            )

            assert cancelled.get("error") == "Order not found"

            print("PASS: Cross-user cancellation blocked")

            placed = await call_tool(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True
                }
            )

            assert placed.get("error") == "Invalid confirmation ID"

            print("PASS: Cross-user confirmation blocked")

    print("\nALL 6 MCP SECURITY TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(main())