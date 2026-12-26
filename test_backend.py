
import httpx

BASE = "http://127.0.0.1:8000"
client = httpx.Client(base_url=BASE, timeout=20)

passed = 0
failed = 0


def check(name, condition):
    global passed, failed

    if condition:
        passed += 1
        print(f"[PASS] {name}")
    else:
        failed += 1
        print(f"[FAIL] {name}")


def create_user():
    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Hyderabad",
            "budget": 1000
        }
    )

    response.raise_for_status()

    return {
        "Authorization": "Bearer " + response.json()["token"]
    }


def run_tests():

    # 1. Server and dataset
    response = client.get("/health")
    check("Server health", response.status_code == 200)

    stats = client.get("/api/stats").json()

    check("120 restaurants", stats["restaurants"] == 120)
    check("3000 dishes", stats["dishes"] == 3000)

    # 2. Authentication
    headers = create_user()
    other_user = create_user()

    response = client.get("/api/profile", headers=headers)
    check("Token authentication", response.status_code == 200)

    response = client.get("/api/profile")
    check("Unauthorized access blocked", response.status_code == 401)

    # 3. Update delivery profile
    response = client.put(
        "/api/profile",
        headers=headers,
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Hyderabad",
            "budget": 1000,
            "address": "Demo delivery address",
            "lat": 17.385,
            "lng": 78.4867
        }
    )

    check("Profile update", response.status_code == 200)

    # 4. Restaurant search
    restaurants = client.get(
        "/api/restaurants",
        params={"city": "Hyderabad"}
    ).json()["restaurants"]

    check("Restaurant search", len(restaurants) > 0)

    safe_dish = None
    nonveg_dish = None
    allergy_dish = None

    for restaurant in restaurants:

        menu = client.get(
            f"/api/restaurants/{restaurant['id']}/menu"
        ).json()["menu"]

        for dish in menu:

            if (
                dish["veg_type"] == "veg"
                and "peanut" not in dish["allergens"]
                and dish["price"] <= 1000
                and safe_dish is None
            ):
                safe_dish = dish

            if dish["veg_type"] == "nonveg":
                nonveg_dish = dish

            if "peanut" in dish["allergens"]:
                allergy_dish = dish

    check("Suitable vegetarian dish found", safe_dish is not None)

    # 5. Diet guardrail
    if nonveg_dish:
        response = client.post(
            "/api/cart/add",
            headers=headers,
            json={
                "dish_id": nonveg_dish["id"],
                "quantity": 1
            }
        )

        check("Non-veg dish blocked", response.status_code == 400)
    else:
        check("Non-veg test dish available", False)

    # 6. Allergy guardrail
    if allergy_dish:
        response = client.post(
            "/api/cart/add",
            headers=headers,
            json={
                "dish_id": allergy_dish["id"],
                "quantity": 1
            }
        )

        check("Peanut allergen blocked", response.status_code == 400)
    else:
        check("Allergy test dish available", False)

    if not safe_dish:
        return

    # 7. Add to cart
    response = client.post(
        "/api/cart/add",
        headers=headers,
        json={
            "dish_id": safe_dish["id"],
            "quantity": 1
        }
    )

    check("Add to cart", response.status_code == 200)

    # 8. View cart
    cart = client.get(
        "/api/cart",
        headers=headers
    ).json()

    check("Cart contains item", len(cart["items"]) == 1)

    # 9. User isolation
    other_cart = client.get(
        "/api/cart",
        headers=other_user
    ).json()

    check("User cart isolation", len(other_cart["items"]) == 0)

    # 10. Order preview
    response = client.post(
        "/api/orders/preview",
        headers=headers
    )

    check("Order preview", response.status_code == 200)

    if response.status_code != 200:
        print(response.text)
        return

    confirmation_id = response.json()["confirmation_id"]

    # 11. Block unconfirmed order
    response = client.post(
        "/api/orders/place",
        headers=headers,
        json={
            "confirmation_id": confirmation_id,
            "confirmed": False
        }
    )

    check("Unconfirmed order blocked", response.status_code == 400)

    # 12. Block another user's confirmation
    response = client.post(
        "/api/orders/place",
        headers=other_user,
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True
        }
    )

    check("Confirmation isolation", response.status_code == 400)

    # 13. Place confirmed order
    response = client.post(
        "/api/orders/place",
        headers=headers,
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True
        }
    )

    check("Place confirmed order", response.status_code == 200)

    if response.status_code != 200:
        print(response.text)
        return

    order_id = response.json()["order_id"]

    # 14. Prevent duplicate orders
    response = client.post(
        "/api/orders/place",
        headers=headers,
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True
        }
    )

    check("Duplicate order blocked", response.status_code == 400)

    # 15. Order tracking
    response = client.get(
        f"/api/orders/{order_id}",
        headers=headers
    )

    check("Order tracking", response.status_code == 200)

    # 16. Order privacy
    response = client.get(
        f"/api/orders/{order_id}",
        headers=other_user
    )

    check("Order privacy", response.status_code == 404)

    # 17. Cancel order
    response = client.post(
        f"/api/orders/{order_id}/cancel",
        headers=headers
    )

    check("Order cancellation", response.status_code == 200)

    # 18. Verify cancellation
    response = client.get(
        f"/api/orders/{order_id}",
        headers=headers
    )

    check(
        "Cancelled status verified",
        response.status_code == 200
        and response.json()["status"] == "CANCELLED"
    )


print("=" * 45)
print("TWIGGY GENIE - AUTOMATED BACKEND TESTS")
print("=" * 45)

try:
    run_tests()
except Exception as error:
    failed += 1
    print("[ERROR]", error)
finally:
    client.close()

print("=" * 45)
print("Passed:", passed)
print("Failed:", failed)
print("Total:", passed + failed)

if failed == 0:
    print("ALL EXECUTED TESTS PASSED!")
else:
    print("SOME TESTS NEED FIXING")

print("=" * 45)
