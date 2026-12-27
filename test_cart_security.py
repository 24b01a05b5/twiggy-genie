import asyncio
import httpx

from test_mcp import (
    MCP_URL, create_user, call,
    ClientSession, streamable_http_client
)

async def main():
    token = create_user()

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
                    session, "search_restaurants",
                    {"quantity": 2, "max_total": 1000}
                )

                dish = search["restaurants"][0]["recommended_dishes"][0]
                did = dish["dish_id"]

                cart = await call(
                    session, "add_to_cart",
                    {"dish_id": did, "quantity": 1}
                )

                assert cart and cart["total"] > 0
                print("[PASS] Initial cart created")

                preview = await call(session, "preview_order")
                old_id = preview["confirmation_id"]

                print("[PASS] Initial preview generated")

                updated = await call(
                    session, "add_to_cart",
                    {"dish_id": did, "quantity": 2}
                )

                assert updated
                assert abs(updated["total"] - 2 * dish["price"]) < 0.01
                print("[PASS] Cart quantity updated")

                rejected = await call(
                    session, "place_order",
                    {
                        "confirmation_id": old_id,
                        "confirmed": True
                    }
                )

                assert rejected is None
                print("[PASS] Old confirmation rejected")

                new_preview = await call(
                    session, "preview_order"
                )

                assert new_preview["confirmation_id"] != old_id
                assert new_preview["total"] == updated["total"]
                print("[PASS] Fresh preview generated")

                removed = await call(
                    session, "add_to_cart",
                    {"dish_id": did, "quantity": 0}
                )

                assert removed is not None
                assert removed["total"] == 0
                print("[PASS] Cart item removed")

                print("\nALL 6 CART SECURITY TESTS PASSED")

asyncio.run(main())
