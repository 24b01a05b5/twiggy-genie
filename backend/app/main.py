
from fastapi import FastAPI, HTTPException

from .data_loader import (
    restaurants,
    dishes,
    restaurant_index,
    menu_index
)

from .database import init_db
from .auth import router as auth_router


# Initialize FastAPI application
app = FastAPI(
    title="Twiggy Genie API",
    description="MCP-powered intelligent food ordering platform",
    version="0.1.0"
)


# Initialize database
init_db()


# Register authentication endpoints
app.include_router(auth_router)


# Home endpoint
@app.get("/", tags=["System"])
def home():
    return {
        "name": "Twiggy Genie",
        "message": "Your AI-powered food ordering assistant",
        "status": "running"
    }


# Health check endpoint
@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "twiggy-genie"
    }


# Dataset statistics
@app.get("/api/stats", tags=["System"])
def dataset_stats():
    return {
        "restaurants": len(restaurants),
        "dishes": len(dishes),
        "cities": sorted({
            r["city"] for r in restaurants
        })
    }


# Restaurant search endpoint
@app.get("/api/restaurants", tags=["Commerce"])
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0,
    open_only: bool = True
):
    results = []

    for restaurant in restaurants:

        if city and restaurant["city"].lower() != city.lower():
            continue

        if cuisine and cuisine.lower() not in str(
            restaurant["cuisine"]
        ).lower():
            continue

        if restaurant["rating"] < min_rating:
            continue

        if open_only and not restaurant["is_open"]:
            continue

        # Exclude untrusted restaurant descriptions
        safe_restaurant = {
            key: value
            for key, value in restaurant.items()
            if key != "description"
        }

        results.append(safe_restaurant)

    results.sort(
        key=lambda r: r["rating"],
        reverse=True
    )

    return {
        "count": len(results),
        "restaurants": results
    }


# Restaurant menu endpoint
@app.get(
    "/api/restaurants/{restaurant_id}/menu",
    tags=["Commerce"]
)
def get_menu(restaurant_id: str):

    restaurant_id = restaurant_id.upper()

    if restaurant_id not in restaurant_index:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = menu_index.get(restaurant_id, [])

    return {
        "restaurant_id": restaurant_id,
        "restaurant_name": restaurant_index[restaurant_id]["name"],
        "count": len(menu),
        "dishes": menu
    }
