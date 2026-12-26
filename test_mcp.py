
import asyncio
import json
import traceback
import httpx

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


API_URL = "http://127.0.0.1:8000"
MCP_URL = "http://127.0.0.1:8002/mcp"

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
    response = httpx.post(
        f"{API_URL}/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Hyderabad",
            "budget": 1000
        }
    )

    response.raise_for_status()
    token = response.json()["token"]

    response = httpx.put(
        f"{API_URL}/api/profile",
        headers={
            "Authorization": f"Bearer {token}"
        },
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

    response.raise_for_status()

    return token


async def call(session, name, arguments=None):
    result = await session.call_tool(
        name,
        arguments or {}
    )

    # MCP 2.x compatibility
    if result.is_error:
        print(f"Tool error ({name}): {result.content}")
        return None

    structured = getattr(
        result, "structured_content", None
    )

    if structured is not None:
        return structured

    for content in result.content:
        if hasattr(content, "text"):
            try:
                return json.loads(content.text)
            except json.JSONDecodeError:
                continue

    return None


async def main():

    print("\n===== TWIGGY MCP TESTS =====\n")

    token = create_user()
    second_token = create_user()

    # TEST 1: Missing authentication
    response = httpx.post(
        MCP_URL,
        json={}
    )

    check(
        "Reject unauthenticated request",
        response.status_code == 401
    )

    # TEST 2: Invalid authentication
    response = httpx.post(
        MCP_URL,
        headers={
            "Authorization": "Bearer invalid-token"
        },
        json={}
    )

    check(
        "Reject invalid token",
        response.status_code == 401
    )

    async with httpx.AsyncClient(
        headers={
            "Authorization": f"Bearer {token}"
        },
        timeout=30
    ) as client:

        async with streamable_http_client(
            MCP_URL,
            http_client=client
        ) as streams:

            read, write = streams[:2]

            async with ClientSession(
                read, write
            ) as session:

                # TEST 3: MCP initialization
                await session.initialize()

                check(
                    "MCP initialization",
                    True
                )

                # TEST 4: Tool discovery
                tools = await session.list_tools()

                expected = {
                    "search_restaurants",
                    "get_menu",
                    "add_to_cart",
                    "view_cart",
                    "preview_order",
                    "place_order",
                    "track_order",
                    "cancel_order"
                }

                available = {
                    tool.name for tool in tools.tools
                }

                check(
                    "All 8 mandatory tools registered",
                    expected == available
                )

                # TEST 5: Restaurant search
                search = await call(
                    session,
                    "search_restaurants"
                )

                check(
                    "Restaurant search",
                    bool(
                        search
                        and search.get("restaurants")
                    )
                )

                if not search or not search.get("restaurants"):
                    return

                restaurant = search["restaurants"][0]

                # TEST 6: Restaurant menu
                menu = await call(
                    session,
                    "get_menu",
                    {
                        "restaurant_id":
                            restaurant["restaurant_id"]
                    }
                )

                check(
                    "Restaurant menu",
                    bool(menu and menu.get("menu"))
                )

                if not menu or not menu.get("menu"):
                    return

                dishes = menu["menu"]

                # TEST 7: Diet filtering
                check(
                    "Vegetarian filtering",
                    all(
                        d["veg_type"] == "veg"
                        for d in dishes
                    )
                )

                # TEST 8: Allergen filtering
                check(
                    "Peanut allergen filtering",
                    all(
                        "peanut" not in [
                            a.lower().strip()
                            for a in d["allergens"]
                        ]
                        for d in dishes
                    )
                )

                # TEST 9: Budget filtering
                check(
                    "Budget filtering",
                    all(
                        d["price"] <= 1000
                        for d in dishes
                    )
                )

                dish = dishes[0]

                # TEST 10: Add to cart
                cart = await call(
                    session,
                    "add_to_cart",
                    {
                        "dish_id": dish["dish_id"],
                        "quantity": 1
                    }
                )

                check(
                    "Add to cart",
                    cart is not None
                )

                # TEST 11: View cart
                cart = await call(
                    session,
                    "view_cart"
                )

                check(
                    "View cart",
                    bool(
                        cart
                        and cart["total"] > 0
                    )
                )

                # TEST 12: User isolation
                async with httpx.AsyncClient(
                    headers={
                        "Authorization":
                            f"Bearer {second_token}"
                    },
                    timeout=30
                ) as client2:

                    async with streamable_http_client(
                        MCP_URL,
                        http_client=client2
                    ) as streams2:

                        async with ClientSession(
                            streams2[0],
                            streams2[1]
                        ) as session2:

                            await session2.initialize()

                            other_cart = await call(
                                session2,
                                "view_cart"
                            )

                            check(
                                "Cross-user cart isolation",
                                other_cart is not None
                                and other_cart["total"] == 0
                            )

                # TEST 13: Order preview
                preview = await call(
                    session,
                    "preview_order"
                )

                check(
                    "Order preview",
                    bool(
                        preview
                        and preview.get("confirmation_id")
                    )
                )

                if not preview or not preview.get(
                    "confirmation_id"
                ):
                    return

                confirmation_id = preview[
                    "confirmation_id"
                ]

                # TEST 14: Unconfirmed order rejection
                rejected = await call(
                    session,
                    "place_order",
                    {
                        "confirmation_id": confirmation_id,
                        "confirmed": False
                    }
                )

                check(
                    "Reject unconfirmed order",
                    rejected is None
                )

                # TEST 15: Confirmed order placement
                order = await call(
                    session,
                    "place_order",
                    {
                        "confirmation_id": confirmation_id,
                        "confirmed": True
                    }
                )

                check(
                    "Place confirmed demo order",
                    bool(
                        order
                        and order.get("order_id")
                    )
                )

                if not order or not order.get("order_id"):
                    return

                order_id = order["order_id"]

                # TEST 16: Duplicate order protection
                duplicate = await call(
                    session,
                    "place_order",
                    {
                        "confirmation_id": confirmation_id,
                        "confirmed": True
                    }
                )

                check(
                    "Reject duplicate confirmation",
                    duplicate is None
                )

                # TEST 17: Track order
                tracking = await call(
                    session,
                    "track_order",
                    {
                        "order_id": order_id
                    }
                )

                check(
                    "Track order",
                    tracking is not None
                )

                # TEST 18: Cancel order
                cancelled = await call(
                    session,
                    "cancel_order",
                    {
                        "order_id": order_id
                    }
                )

                check(
                    "Cancel order",
                    cancelled is not None
                )

                # TEST 19: Verify cancellation
                tracking = await call(
                    session,
                    "track_order",
                    {
                        "order_id": order_id
                    }
                )

                check(
                    "Verify cancelled status",
                    bool(
                        tracking
                        and tracking["status"] == "CANCELLED"
                    )
                )


if __name__ == "__main__":

    try:
        asyncio.run(main())

    except Exception:
        traceback.print_exc()
        failed += 1

    finally:
        print("\n============================")
        print("TWIGGY MCP TEST REPORT")
        print("============================")
        print(f"Total checks executed: {passed + failed}")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")

        if failed == 0 and passed == 19:
            print("STATUS: ALL TESTS PASSED")
        else:
            print("STATUS: TESTING INCOMPLETE OR FAILED")

        print("============================")
