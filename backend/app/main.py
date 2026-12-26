
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .data_loader import (
    restaurants,
    dishes,
    restaurant_index,
    menu_index
)

from .database import init_db
from .auth import router as auth_router
from .commerce import router as commerce_router
from .agent import router as agent_router


# FastAPI application

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP",
    version="1.0.0"
)


# CORS configuration

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# Initialize database

init_db()


# Register API routers

app.include_router(auth_router)
app.include_router(commerce_router)
app.include_router(agent_router)


# Root endpoint

@app.get("/")
def root():

    return {
        "name": "Twiggy Genie API",
        "version": "1.0.0",
        "status": "running",
        "message": "Welcome to Twiggy Genie",
        "docs": "/docs"
    }


# Health check

@app.get("/health")
def health():

    return {
        "status": "healthy"
    }


# Dataset statistics

@app.get("/api/stats")
def get_stats():

    cities = sorted({
        restaurant["city"]
        for restaurant in restaurants
    })

    return {
        "restaurants": len(restaurants),
        "dishes": len(dishes),
        "cities": cities,
        "total_cities": len(cities)
    }


# Search restaurants

@app.get("/api/restaurants")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float = 0,
    open_only: bool = True
):

    results = []

    for restaurant in restaurants:

        if city and (
            restaurant["city"].lower()
            != city.lower()
        ):
            continue

        if cuisine and (
            cuisine.lower()
            not in str(
                restaurant["cuisine"]
            ).lower()
        ):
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
        key=lambda restaurant: restaurant["rating"],
        reverse=True
    )

    return {
        "count": len(results),
        "restaurants": results
    }


# Restaurant menu

@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):

    restaurant_id = restaurant_id.upper()

    restaurant = restaurant_index.get(
        restaurant_id
    )

    if not restaurant:

        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = menu_index.get(
        restaurant_id,
        []
    )

    return {
        "restaurant_id": restaurant_id,
        "restaurant_name": restaurant["name"],
        "is_open": restaurant["is_open"],
        "count": len(menu),
        "menu": menu
    }
