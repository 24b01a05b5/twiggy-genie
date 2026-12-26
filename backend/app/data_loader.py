
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "dataset"


def load_json(filename):
    files = list(DATA_DIR.rglob(filename))

    if len(files) != 1:
        raise RuntimeError(
            f"Expected one {filename}, found {len(files)}"
        )

    with files[0].open("r", encoding="utf-8") as file:
        return json.load(file)


restaurants = load_json("restaurants.json")
dishes = load_json("dishes.json")

restaurant_index = {
    restaurant["id"]: restaurant
    for restaurant in restaurants
}

dish_index = {
    dish["id"]: dish
    for dish in dishes
}

menu_index = {}

for dish in dishes:
    restaurant_id = dish["restaurant_id"]
    menu_index.setdefault(restaurant_id, []).append(dish)
