
from fastapi import HTTPException


def normalize(value):
    return value.strip().lower().replace(" ", "_")


def check_diet(dish, user):
    diet = user["diet"]
    veg_type = dish["veg_type"]

    if diet == "veg":
        return veg_type == "veg"

    if diet == "jain":
        return (
            veg_type == "veg"
            and dish["jain_friendly"]
        )

    if diet == "eggetarian":
        return veg_type in ("veg", "egg")

    return diet == "nonveg"


def check_allergens(dish, user):
    user_allergens = {
        normalize(a) for a in user["allergens"]
    }

    dish_allergens = {
        normalize(a) for a in dish["allergens"]
    }

    return sorted(user_allergens & dish_allergens)


def validate_dish(dish, user):
    conflicts = check_allergens(dish, user)

    if conflicts:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "ALLERGEN_CONFLICT",
                "message": "Dish contains restricted allergens",
                "allergens": conflicts
            }
        )

    if not check_diet(dish, user):
        raise HTTPException(
            status_code=400,
            detail={
                "code": "DIET_CONFLICT",
                "message": "Dish violates dietary preferences"
            }
        )


def validate_restaurant(restaurant):
    if not restaurant["is_open"]:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is currently closed"
        )


def check_budget(total, user):
    return {
        "total": total,
        "budget": user["budget"],
        "within_budget": total <= user["budget"],
        "requires_extra_confirmation": total > 2000
    }
