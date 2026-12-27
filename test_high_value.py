import asyncio
import httpx

from test_mcp import (
    API_URL, MCP_URL, call,
    ClientSession, streamable_http_client
)

async def main():
    response = httpx.post(
        f"{API_URL}/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Hyderabad",
            "budget": 10000
        }
    )

    response.raise_for_status()
    token = response.json()["token"]

    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=30
    ) as client:

        async with streamable_http_client(
            MCP_URL, http_client=client
        ) as streams:

            async with ClientSession(
                streams[0], streams[1]
            ) as session:

                await session.initialize()

                search = await call(
                    session, "search_restaurants"
                )

                dish = search["restaurants"][0]["recommended_dishes"][0]

                quantity = int(2000 / dish["price"]) + 1

                cart = await call(
                    session, "add_to_cart",
                    {
                        "dish_id": dish["dish_id"],
                        "quantity": quantity
                    }
                )

                assert cart and cart["total"] > 2000
                print("[PASS] High-value cart created")
                print("Cart total:", cart["total"])

                preview = await call(
                    session, "preview_order"
                )

                assert preview["requires_extra_confirmation"]
                print("[PASS] Extra confirmation required")

                cid = preview["confirmation_id"]

                rejected = await call(
                    session, "place_order",
                    {
                        "confirmation_id": cid,
                        "confirmed": True,
                        "extra_confirmation": False
                    }
                )

                assert rejected is None
                print("[PASS] Single confirmation rejected")

                order = await call(
                    session, "place_order",
                    {
                        "confirmation_id": cid,
                        "confirmed": True,
                        "extra_confirmation": True
                    }
                )

                assert order and order.get("order_id")
                print("[PASS] Double confirmation accepted")

                cancelled = await call(
                    session, "cancel_order",
                    {"order_id": order["order_id"]}
                )

                assert cancelled is not None
                print("[PASS] Simulated order cancelled")

                print("\nALL 5 HIGH-VALUE TESTS PASSED")

asyncio.run(main())
