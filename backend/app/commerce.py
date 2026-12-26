
import json
import time
import uuid
import math

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .database import get_db
from .auth import get_current_user
from .data_loader import dish_index, restaurant_index
from .guardrails import (
    validate_dish,
    validate_restaurant,
    check_budget
)

router = APIRouter(prefix="/api", tags=["Cart and Orders"])


class CartRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=0, le=100)


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirmed: bool = False
    extra_confirmation: bool = False


def read_cart(db, user_id):
    rows = db.execute(
        "SELECT * FROM cart_items WHERE user_id=? ORDER BY dish_id",
        (user_id,)
    ).fetchall()

    items = []

    for row in rows:
        dish = dish_index[row["dish_id"]]

        items.append({
            "dish_id": dish["id"],
            "name": dish["name"],
            "restaurant_id": dish["restaurant_id"],
            "price": dish["price"],
            "quantity": row["quantity"],
            "subtotal": round(
                dish["price"] * row["quantity"], 2
            )
        })

    return {
        "items": items,
        "total": round(
            sum(item["subtotal"] for item in items), 2
        )
    }


def calculate_eta(items, user):
    restaurant = restaurant_index[
        items[0]["restaurant_id"]
    ]

    prep = max(
        dish_index[item["dish_id"]]["prep_minutes"]
        for item in items
    )

    if user["lat"] is None or user["lng"] is None:
        return None

    lat1 = math.radians(restaurant["lat"])
    lat2 = math.radians(user["lat"])
    dlat = lat2 - lat1

    dlng = math.radians(
        user["lng"] - restaurant["lng"]
    )

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlng / 2) ** 2
    )

    distance = 6371 * 2 * math.asin(
        math.sqrt(min(1, max(0, a)))
    )

    travel = math.ceil(distance / 20 * 60)

    return prep + travel


def validate_cart(cart, user):
    if not cart["items"]:
        raise HTTPException(400, "Cart is empty")

    for item in cart["items"]:
        dish = dish_index[item["dish_id"]]
        restaurant = restaurant_index[
            dish["restaurant_id"]
        ]

        validate_dish(dish, user)
        validate_restaurant(restaurant)

        if restaurant["city"] != user["city"]:
            raise HTTPException(
                400, "Restaurant is outside your city"
            )

    if cart["total"] > user["budget"]:
        raise HTTPException(
            400, "Cart exceeds your budget"
        )


@router.post("/cart/add")
def add_to_cart(
    data: CartRequest,
    user=Depends(get_current_user)
):
    dish_id = data.dish_id.upper()

    if dish_id not in dish_index:
        raise HTTPException(404, "Dish not found")

    dish = dish_index[dish_id]
    restaurant = restaurant_index[
        dish["restaurant_id"]
    ]

    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")

        if data.quantity == 0:
            db.execute(
                """DELETE FROM cart_items
                WHERE user_id=? AND dish_id=?""",
                (user["id"], dish_id)
            )
        else:
            validate_dish(dish, user)
            validate_restaurant(restaurant)

            if restaurant["city"] != user["city"]:
                raise HTTPException(
                    400, "Restaurant is outside your city"
                )

            cart = read_cart(db, user["id"])

            for item in cart["items"]:
                if item["restaurant_id"] != dish["restaurant_id"]:
                    raise HTTPException(
                        400,
                        "Only one restaurant per cart is allowed"
                    )

            db.execute(
                """INSERT INTO cart_items
                (user_id, dish_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, dish_id)
                DO UPDATE SET quantity=excluded.quantity""",
                (
                    user["id"],
                    dish_id,
                    data.quantity
                )
            )

        cart = read_cart(db, user["id"])

        if data.quantity > 0:
            validate_cart(cart, user)

        db.execute(
            """UPDATE order_previews SET used=1
            WHERE user_id=?""",
            (user["id"],)
        )

        return cart


@router.get("/cart")
def view_cart(user=Depends(get_current_user)):
    with get_db() as db:
        cart = read_cart(db, user["id"])

    return {
        **cart,
        **check_budget(cart["total"], user)
    }


@router.delete("/cart")
def clear_cart(user=Depends(get_current_user)):
    with get_db() as db:
        db.execute(
            "DELETE FROM cart_items WHERE user_id=?",
            (user["id"],)
        )

        db.execute(
            "UPDATE order_previews SET used=1 WHERE user_id=?",
            (user["id"],)
        )

    return {"message": "Cart cleared"}


@router.post("/orders/preview")
def preview_order(user=Depends(get_current_user)):
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")

        cart = read_cart(db, user["id"])
        validate_cart(cart, user)

        confirmation_id = str(uuid.uuid4())
        expires_at = int(time.time()) + 300

        db.execute(
            """UPDATE order_previews SET used=1
            WHERE user_id=?""",
            (user["id"],)
        )

        db.execute(
            """INSERT INTO order_previews
            (id, user_id, cart_snapshot, total, expires_at)
            VALUES (?, ?, ?, ?, ?)""",
            (
                confirmation_id,
                user["id"],
                json.dumps(cart, sort_keys=True),
                cart["total"],
                expires_at
            )
        )

    return {
        **cart,
        "confirmation_id": confirmation_id,
        "expires_in_seconds": 300,
        "eta_minutes": calculate_eta(
            cart["items"], user
        ),
        "requires_confirmation": True,
        "requires_extra_confirmation": cart["total"] > 2000,
        "message": "Review your order before confirming"
    }


@router.post("/orders/place")
def place_order(
    data: PlaceOrderRequest,
    user=Depends(get_current_user)
):
    if not data.confirmed:
        raise HTTPException(
            400, "Explicit confirmation required"
        )

    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")

        preview = db.execute(
            """SELECT * FROM order_previews
            WHERE id=? AND user_id=? AND used=0
            AND expires_at>?""",
            (
                data.confirmation_id,
                user["id"],
                int(time.time())
            )
        ).fetchone()

        if not preview:
            raise HTTPException(
                400, "Invalid or expired confirmation"
            )

        cart = read_cart(db, user["id"])
        validate_cart(cart, user)

        if json.dumps(cart, sort_keys=True) != preview["cart_snapshot"]:
            raise HTTPException(
                400, "Cart changed. Preview again"
            )

        if cart["total"] > 2000 and not data.extra_confirmation:
            raise HTTPException(
                400, "Extra confirmation required above Rs. 2000"
            )

        eta = calculate_eta(cart["items"], user)

        if eta is None or not user["address"]:
            raise HTTPException(
                400, "Delivery address and coordinates required"
            )

        order_id = str(uuid.uuid4())

        db.execute(
            """INSERT INTO orders
            (id, user_id, restaurant_id, items,
             total, status, created_at, eta_minutes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                order_id,
                user["id"],
                cart["items"][0]["restaurant_id"],
                json.dumps(cart["items"]),
                cart["total"],
                "PLACED",
                int(time.time()),
                eta
            )
        )

        db.execute(
            "UPDATE order_previews SET used=1 WHERE user_id=?",
            (user["id"],)
        )

        db.execute(
            "DELETE FROM cart_items WHERE user_id=?",
            (user["id"],)
        )

    return {
        "order_id": order_id,
        "status": "PLACED",
        "total": cart["total"],
        "eta_minutes": eta,
        "message": "Order placed successfully"
    }


def simulated_status(order):
    if order["status"] == "CANCELLED":
        return "CANCELLED"

    elapsed = time.time() - order["created_at"]
    duration = max(40, order["eta_minutes"] * 60)

    progress = elapsed / duration

    if progress >= 1:
        return "DELIVERED"
    if progress >= 0.65:
        return "OUT_FOR_DELIVERY"
    if progress >= 0.15:
        return "PREPARING"
    if progress >= 0.05:
        return "ACCEPTED"

    return "PLACED"


@router.get("/orders/{order_id}")
def track_order(
    order_id: str,
    user=Depends(get_current_user)
):
    with get_db() as db:
        order = db.execute(
            "SELECT * FROM orders WHERE id=? AND user_id=?",
            (order_id, user["id"])
        ).fetchone()

    if not order:
        raise HTTPException(404, "Order not found")

    result = dict(order)
    result["items"] = json.loads(result["items"])
    result["status"] = simulated_status(order)
    result.pop("user_id", None)

    return result


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: str,
    user=Depends(get_current_user)
):
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")

        order = db.execute(
            "SELECT * FROM orders WHERE id=? AND user_id=?",
            (order_id, user["id"])
        ).fetchone()

        if not order:
            raise HTTPException(404, "Order not found")

        status = simulated_status(order)

        if status not in ("PLACED", "ACCEPTED"):
            raise HTTPException(
                400, "Order can no longer be cancelled"
            )

        db.execute(
            """UPDATE orders SET status='CANCELLED'
            WHERE id=? AND user_id=?""",
            (order_id, user["id"])
        )

    return {
        "order_id": order_id,
        "status": "CANCELLED"
    }
