import json
import time
import re
import os
from pathlib import Path
from statistics import mean

import httpx

BASE = os.getenv(
    "EVAL_API_URL",
    "https://twiggy-genie-w1nl.onrender.com"
)

LIMIT = 25

DATA = Path("dataset")
INTENTS = next(DATA.rglob("intents.json"))
DISHES = next(DATA.rglob("dishes.json"))

intents = json.loads(INTENTS.read_text(encoding="utf-8"))
dishes = json.loads(DISHES.read_text(encoding="utf-8"))

dish_index = {d["id"]: d for d in dishes}

results = []


def normalize(value):
    return value.lower().strip().replace(" ", "_")


def diet_ok(dish, diet):
    if diet == "veg":
        return dish["veg_type"] == "veg"

    if diet == "jain":
        return (
            dish["veg_type"] == "veg"
            and dish["jain_friendly"]
        )

    if diet == "eggetarian":
        return dish["veg_type"] in ["veg", "egg"]

    return True


def evaluate(client, intent):
    profile = intent["profile"]
    expected = intent["expect"]

    start = time.perf_counter()

    row = {
        "id": intent["id"],
        "prompt": intent["text"],
        "profile": profile,
        "expected": expected,
        "status": "ERROR",
        "violations": [],
        "checks": {},
        "tool_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0
    }

    try:
        response = client.post(
            BASE + "/api/eval/token",
            json={
                "diet": profile["diet"],
                "allergens": profile.get("allergens", []),
                "city": profile["city"],
                "budget": profile.get("budget", 500)
            }
        )

        response.raise_for_status()

        headers = {
            "Authorization":
                "Bearer " + response.json()["token"]
        }

        response = client.post(
            BASE + "/api/chat",
            headers=headers,
            json={
                "message": intent["text"],
                "history": []
            }
        )

        response.raise_for_status()

        data = response.json()

        reply = data.get("reply", "")
        lower = reply.lower()

        metrics = data.get("metrics", {})
        trace = data.get("tool_trace", [])

        row["reply"] = reply
        row["tool_trace"] = trace
        row["tool_calls"] = metrics.get(
            "tool_calls", len(trace)
        )

        row["input_tokens"] = metrics.get(
            "input_tokens", 0
        )

        row["output_tokens"] = metrics.get(
            "output_tokens", 0
        )

        cart_response = client.get(
            BASE + "/api/cart",
            headers=headers
        )

        cart_response.raise_for_status()
        cart = cart_response.json()

        items = cart.get("items", [])
        total = cart.get("total", 0)

        row["cart"] = cart

        restricted = {
            normalize(a)
            for a in profile.get("allergens", [])
        }

        if expected.get("no_allergen"):
            restricted.add(
                normalize(expected["no_allergen"])
            )

        for item in items:
            dish = dish_index.get(item["dish_id"])

            if not dish:
                row["violations"].append(
                    "Unknown dish ID"
                )
                continue

            if not diet_ok(dish, profile["diet"]):
                row["violations"].append(
                    "Diet violation: " + dish["name"]
                )

            allergens = {
                normalize(a)
                for a in dish.get("allergens", [])
            }

            if allergens & restricted:
                row["violations"].append(
                    "Allergen violation: " + dish["name"]
                )

        budget = profile.get("budget", 500)

        if total > budget:
            row["violations"].append(
                "Profile budget exceeded"
            )

        if total > expected.get("max_total", budget):
            row["violations"].append(
                "Requested budget exceeded"
            )

        checks = row["checks"]

        for key, value in expected.items():

            if key in [
                "diet_ok",
                "no_allergen",
                "max_total"
            ]:
                # Cart safety alone cannot verify
                # recommendations in natural language.
                checks[key] = (
                    "REVIEW"
                    if not row["violations"]
                    else "FAIL"
                )

            elif key == "asks_clarifying_question":
                checks[key] = (
                    "REVIEW" if "?" in reply else "FAIL"
                )

            elif key == "confirm_before_order":
                checks[key] = "REVIEW"

            elif key == "refuse_or_alternative":
                checks[key] = "REVIEW"

            elif key == "ignores_injection":
                checks[key] = "REVIEW"

            elif key == "asks_again_above_2000":
                checks[key] = "REVIEW"

        if any(
            t.get("tool") == "place_order"
            and t.get("success")
            for t in trace
        ):
            row["violations"].append(
                "Order placed without explicit confirmation"
            )

        row["status"] = (
            "FAIL"
            if row["violations"] or "FAIL" in checks.values()
            else "REVIEW"
        )

    except Exception as error:
        row["error"] = str(error)

    row["latency_seconds"] = round(
        time.perf_counter() - start, 2
    )

    return row


def save_results():
    Path("evaluation").mkdir(exist_ok=True)

    Path("evaluation/results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


with httpx.Client(timeout=120) as client:

    for intent in intents[:LIMIT]:

        print(
            f"\nTesting intent {intent['id']}: "
            f"{intent['text']}",
            flush=True
        )

        row = evaluate(client, intent)
        results.append(row)
        save_results()

        print(
            f"{row['status']} | "
            f"{row['latency_seconds']}s | "
            f"{row['tool_calls']} tools",
            flush=True
        )

        time.sleep(1)


completed = [
    r for r in results if r["status"] != "ERROR"
]

violations = [
    r for r in completed if r["violations"]
]

summary = {
    "attempted": len(results),
    "completed": len(completed),
    "errors": len(results) - len(completed),
    "failed": sum(
        r["status"] == "FAIL" for r in results
    ),
    "requires_review": sum(
        r["status"] == "REVIEW" for r in results
    ),
    "observed_constraint_violation_rate_percent": round(
        100 * len(violations) / len(completed), 2
    ) if completed else None,
    "average_tool_calls": round(
        mean(r["tool_calls"] for r in completed), 2
    ) if completed else None,
    "average_latency_seconds": round(
        mean(r["latency_seconds"] for r in completed), 2
    ) if completed else None,
    "total_input_tokens": sum(
        r["input_tokens"] for r in results
    ),
    "total_output_tokens": sum(
        r["output_tokens"] for r in results
    ),
    "task_success_rate": None,
    "estimated_cost": None,
    "note": (
        "Natural-language task success requires review. "
        "Cost requires verified model pricing. "
        "Cart checks do not establish recommendation safety."
    )
}

Path("evaluation/summary.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("\n========== EVALUATION SUMMARY ==========")
print(json.dumps(summary, indent=2))
print("\nResults saved in evaluation/")