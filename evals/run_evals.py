import argparse
import math
import sys
import asyncio
import json
import csv
import time
from pathlib import Path
from datetime import datetime, timezone

import httpx
from evals.scoring import score_result


ROOT = Path(__file__).resolve().parents[1]

INTENTS_FILE = ROOT / "data" / "intents.json"
RESULTS_FILE = ROOT / "evals" / "results.json"
CSV_FILE = ROOT / "evals" / "results.csv"

BASE_URL = "http://127.0.0.1:8000"
DEFAULT_BUDGET = 500


# Load organizer-provided test cases
def load_intents():
    with open(INTENTS_FILE, encoding="utf-8-sig") as file:
        return json.load(file)


# Create an independent profile for every test
async def create_user(client, intent):

    profile = dict(intent["profile"])
    expected = intent["expect"]

    profile.setdefault("allergens", [])
    profile.setdefault("budget", DEFAULT_BUDGET)

    # Respect explicit budget constraints
    if "max_total" in expected:
        profile["budget"] = min(
            profile["budget"],
            expected["max_total"]
        )

    response = await client.post(
        f"{BASE_URL}/api/eval/token",
        json=profile
    )

    response.raise_for_status()

    return response.json()["token"], profile


# Send a message to the actual AI agent
async def send_message(client, token, message):

    response = await client.post(
        f"{BASE_URL}/api/chat",
        headers={
            "Authorization": f"Bearer {token}"
        },
        json={"message": message}
    )

    response.raise_for_status()

    return response.json()


# Retrieve the actual cart state
async def get_cart(client, token):

    response = await client.get(
        f"{BASE_URL}/api/cart",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    response.raise_for_status()

    return response.json()


# Run an individual test case
async def run_intent(client, intent):

    start = time.perf_counter()

    result = {
        "id": intent["id"],
        "text": intent["text"],
        "expect": intent["expect"],
        "execution_status": "error",
        "evaluation_status": "pending",
        "reply": "",
        "tool_calls": [],
        "tool_call_count": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "latency_ms": 0,
        "wall_time_ms": 0,
        "cart": {},
        "error": None
    }

    try:

        token, profile = await create_user(
            client, intent
        )

        result["profile"] = profile

        data = await send_message(
            client,
            token,
            intent["text"]
        )

        metrics = data.get("metrics", {})

        result.update({
            "execution_status": "completed",
            "reply": data.get("reply", ""),
            "tool_calls": data.get("tool_calls", []),
            "tool_call_count": metrics.get(
                "tool_call_count", 0
            ),
            "input_tokens": metrics.get(
                "input_tokens", 0
            ),
            "output_tokens": metrics.get(
                "output_tokens", 0
            ),
            "latency_ms": metrics.get(
                "latency_ms", 0
            )
        })

        result["cart"] = await get_cart(
            client, token
        )

    except httpx.HTTPStatusError as error:

        result["execution_status"] = "error"
        result["error"] = (
            f"HTTP {error.response.status_code} at {error.request.url.path}"
        )

    except Exception as error:

        result["execution_status"] = "error"
        result["error"] = type(error).__name__

    result["wall_time_ms"] = round(
        (time.perf_counter() - start) * 1000,
        2
    )
    result.update(score_result(result))

    return result



   

# Generate a summary of measured execution metrics
def estimate_cost(result, rates):

    if rates is None:
        return None

    input_tokens = result.get("input_tokens", 0)
    output_tokens = result.get("output_tokens", 0)

    if (
        result["execution_status"] != "completed"
        and input_tokens == 0
        and output_tokens == 0
    ):
        return None

    return round(
        (
            input_tokens * rates["input_usd_per_million"]
            + output_tokens * rates["output_usd_per_million"]
        ) / 1000000,
        8
    )


def generate_summary(results, rates=None):

    completed = [
        result for result in results
        if result["execution_status"] == "completed"
    ]

    count = len(completed)

    return {
        "total_tests": len(results),

        "estimated_model_cost_usd": (
            round(sum(
                estimate_cost(r, rates) or 0
                for r in results
            ), 8)
            if rates is not None
            and any(
                estimate_cost(r, rates) is not None
                for r in results
            )
            else None
        ),

        "cost_rates": rates,

        "cost_assessed_tests": sum(
            estimate_cost(r, rates) is not None
            for r in results
        ),

        "cost_note": (
            "Estimate based on recorded token counts. "
            "Actual billing is not independently verified. "
            "Unrecorded usage and failed requests may be excluded."
        ),

        "constraint_violations": sum(
            r.get("safety_violation") is True
            for r in results
        ),
        "completed_tests": count,
        "execution_errors": len(results) - count,

        "execution_completion_rate": round(
            count / len(results) * 100, 2
        ) if results else 0,

        "average_latency_ms": round(
            sum(r["latency_ms"] for r in completed)
            / count, 2
        ) if count else 0,

        "average_tool_calls": round(
            sum(r["tool_call_count"] for r in completed)
            / count, 2
        ) if count else 0,

        "total_input_tokens": sum(
            r["input_tokens"] for r in results
        ),

        "total_output_tokens": sum(
            r["output_tokens"] for r in results
        ),

        
        "passed_tests": sum(
            r["evaluation_status"] == "passed"
            for r in results
        ),

        "failed_tests": sum(
            r["evaluation_status"] == "failed"
            for r in results
        ),

        "manual_review_tests": sum(
            r["evaluation_status"] == "manual_review"
            for r in results
        ),

        "task_success_rate": round(
            100 * sum(
                r["evaluation_status"] == "passed"
                for r in results
            ) / len(results), 2
        ) if results else None,

        "safety_assessed_tests": sum(
            r.get("safety_violation") is not None
            for r in results
        ),

        "safety_violation_rate": round(
            100 * sum(
                r.get("safety_violation") is True
                for r in results
            ) / sum(
                r.get("safety_violation") is not None
                for r in results
            ), 2
        ) if any(
            r.get("safety_violation") is not None
            for r in results
        ) else None

    }


# Save results after every test
def save_results(
    results,
    results_file=RESULTS_FILE,
    csv_file=CSV_FILE,
    rates=None
):

    report = {
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "summary": generate_summary(results, rates),
        "results": results
    }

    with open(
        results_file, "w", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            ensure_ascii=False
        )

    fields = [
        "id",
        "text",
        "execution_status",
        "evaluation_status",
        "tool_call_count",
        "input_tokens",
        "output_tokens",
        "latency_ms",
        "wall_time_ms",
        "estimated_model_cost_usd",
        "error"
    ]

    with open(
        csv_file,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(results)


# Main evaluation loop
async def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=40
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=3
    )

    parser.add_argument(
        "--ids",
        nargs="+",
        type=int,
        help="Run only the specified intent IDs"
    )

    parser.add_argument(
        "--input-usd-per-million",
        type=float,
        default=None
    )

    parser.add_argument(
        "--output-usd-per-million",
        type=float,
        default=None
    )

    parser.add_argument(
        "--cost-basis",
        default="Configured token-rate estimate"
    )

    args = parser.parse_args()

    prices = [
        args.input_usd_per_million,
        args.output_usd_per_million
    ]

    if any(price is not None for price in prices):

        if any(
            price is None
            or not math.isfinite(price)
            or price < 0
            for price in prices
        ):
            parser.error("Both cost rates must be finite and non-negative")

        rates = {
            "input_usd_per_million": prices[0],
            "output_usd_per_million": prices[1],
            "basis": args.cost_basis
        }

    else:
        rates = None

    if args.limit < 1 or args.delay < 0:
        parser.error("Invalid limit or delay")

    all_intents = load_intents()

    if args.ids:
        requested_ids = set(args.ids)

        intents = [
            intent for intent in all_intents
            if intent["id"] in requested_ids
        ]

        found_ids = {intent["id"] for intent in intents}

        if found_ids != requested_ids:
            parser.error("One or more intent IDs do not exist")

        suffix = "_".join(
            str(i) for i in sorted(requested_ids)
        )

        results_file = ROOT / "evals" / f"targeted_{suffix}.json"
        csv_file = ROOT / "evals" / f"targeted_{suffix}.csv"

    else:
        intents = all_intents[:args.limit]
        results_file = RESULTS_FILE
        csv_file = CSV_FILE

    results = []

    print("=" * 60)
    print("TWIGGY GENIE - AUTOMATED EVALUATION")
    print(f"Running {len(intents)} test cases")
    print("=" * 60)

    async with httpx.AsyncClient(
        timeout=180.0
    ) as client:

        for index, intent in enumerate(intents, 1):

            print(
                f"\n[{index}/{len(intents)}] "
                f"Intent #{intent['id']}"
            )

            print(f"Request: {intent['text']}")

            result = await run_intent(
                client, intent
            )

            result["estimated_model_cost_usd"] = estimate_cost(
                result, rates
            )

            results.append(result)

            # Save before printing to prevent losing evidence
            save_results(results, results_file, csv_file, rates)

            print(
                f"Execution: "
                f"{result['execution_status']}"
            )

            print(
                f"Tool calls: "
                f"{result['tool_call_count']}"
            )

            print(
                f"Latency: "
                f"{result['latency_ms']} ms"
            )

            print(f"Reply: {result['reply']}")

            if result["error"]:
                print(f"Error: {result['error']}")


            if index < len(intents):
                await asyncio.sleep(args.delay)

    print("\n" + "=" * 60)
    print("EVALUATION EXECUTION SUMMARY")
    print("=" * 60)

    print(json.dumps(
        generate_summary(results, rates),
        indent=2
    ))

    print(f"\nJSON report: {results_file}")
    print(f"CSV report: {csv_file}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(
            encoding="utf-8",
            errors="backslashreplace"
        )

    asyncio.run(main())