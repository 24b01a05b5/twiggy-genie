from contextlib import asynccontextmanager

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
from .mcp_server import app as public_mcp_app, mcp_app


@asynccontextmanager
async def lifespan(app_instance):
    init_db()

    async with mcp_app.router.lifespan_context(mcp_app):
        yield


app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP",
    version="1.0.0",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "https://twiggy-genie-psi-dusky.vercel.app"
],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"]
)


app.include_router(auth_router)
app.include_router(commerce_router)
app.include_router(agent_router)


@app.get("/")
def home():
    return {
        "name": "Twiggy Genie API",
        "version": "1.0.0",
        "status": "running",
        "message": "AI-powered food ordering platform",
        "docs": "/docs",
        "mcp": "/mcp"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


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


@app.get("/api/restaurants")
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

        item = dict(restaurant)
        item.pop("description", None)

        results.append(item)

    results.sort(
        key=lambda item: item["rating"],
        reverse=True
    )

    return {
        "count": len(results),
        "restaurants": results
    }


@app.get("/api/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: str):

    restaurant_id = restaurant_id.upper()

    restaurant = restaurant_index.get(restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    menu = menu_index.get(restaurant_id, [])

    return {
        "restaurant_id": restaurant_id,
        "restaurant_name": restaurant["name"],
        "is_open": restaurant["is_open"],
        "count": len(menu),
        "menu": menu
    }


class MCPGateway:

    def __init__(self, api_app, mcp_app):
        self.api_app = api_app
        self.mcp_app = mcp_app

    async def __call__(self, scope, receive, send):

        if (
            scope["type"] == "http"
            and scope.get("path") == "/mcp"
        ):
            await self.mcp_app(scope, receive, send)

        else:
            await self.api_app(scope, receive, send)


deployment_app = MCPGateway(app, public_mcp_app)