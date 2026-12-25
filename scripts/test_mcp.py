import asyncio
import json
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


MCP_URL = "http://127.0.0.1:8000/mcp/"


async def main():

        # Automatically generate a fresh test user and token
    async with httpx.AsyncClient() as client:

        response = await client.post(
            "http://127.0.0.1:8000/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 500
            }
        )

        response.raise_for_status()

        token = response.json()["token"]

    print("Test authentication token generated successfully")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers
    ) as (read, write, _):

        async with ClientSession(read, write) as session:

            # Initialize MCP connection
            await session.initialize()

            print("\nMCP connection successful!")

            # Discover available tools
            result = await session.list_tools()

            print(f"\nTotal tools: {len(result.tools)}")

            for tool in result.tools:
                print(f" - {tool.name}")

            # Execute first MCP tool
            print("\nTesting view_cart...")

            cart = await session.call_tool(
                "view_cart",
                arguments={}
            )

            print(
                json.dumps(
                    cart.model_dump(mode="json"),
                    indent=2
                )
            )

            # Execute second MCP tool
            print("\nTesting search_restaurants...")

            restaurants = await session.call_tool(
                "search_restaurants",
                arguments={
                    "cuisine": "South Indian",
                    "limit": 3
                }
            )

            print(
                json.dumps(
                    restaurants.model_dump(mode="json"),
                    indent=2
                )
            )


if __name__ == "__main__":
    asyncio.run(main())