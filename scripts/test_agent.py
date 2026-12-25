import asyncio
import json
import httpx
import traceback

from backend.app.agent import chat


async def main():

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

    print("=" * 50)
    print("WELCOME TO TWIGGY GENIE")
    print("=" * 50)

    print("Diet: Vegetarian")
    print("Allergy: Peanut")
    print("City: Bengaluru")
    print("Budget: Rs. 500")
    print("Type 'exit' to quit.\n")

    while True:

        message = input("\nYou: ").strip()

        if message.lower() == "exit":
            break

        if not message:
            continue

        try:

            result = await chat(token, message)

            print("\nTwiggy Genie:")
            print(result["reply"])

            print("\nTool calls:")
            print(json.dumps(
                result["tool_calls"],
                indent=2
            ))

            print("\nMetrics:")
            print(json.dumps(
                result["metrics"],
                indent=2
            ))

        except Exception as error:

         print(f"\nError: {error}")

         traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())