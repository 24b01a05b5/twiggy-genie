import httpx
import json

BASE = "http://127.0.0.1:52973"

response = httpx.post(
    f"{BASE}/api/eval/token",
    json={
        "diet": "veg",
        "allergens": ["peanut"],
        "city": "Hyderabad",
        "budget": 500
    }
)

response.raise_for_status()
token = response.json()["token"]

headers = {"Authorization": f"Bearer {token}"}
history = []

messages = [
    "Suggest one vegetarian dish under Rs.200 without peanuts.",
    "Add your first suggestion to my cart.",
    "Make it two and preview my order."
]

for i, message in enumerate(messages, 1):

    print(f"\n===== TURN {i} =====")
    print("USER:", message)

    response = httpx.post(
        f"{BASE}/api/chat",
        headers=headers,
        json={
            "message": message,
            "history": history
        },
        timeout=120
    )

    response.raise_for_status()
    data = response.json()

    print("GENIE:", data["reply"])

    print("TOOLS:", json.dumps(
        data.get("tool_trace", []), indent=2
    ))

    print("PREVIEW:", json.dumps(
        data.get("pending_confirmation"), indent=2
    ))

    history.extend([
        {"role": "user", "text": message},
        {"role": "assistant", "text": data["reply"]}
    ])

cart = httpx.get(
    f"{BASE}/api/cart",
    headers=headers
)

cart.raise_for_status()

print("\n===== FINAL CART =====")
print(json.dumps(cart.json(), indent=2))
