
from fastapi import FastAPI

app = FastAPI(
    title="Twiggy Genie API",
    description="MCP-powered intelligent food ordering platform",
    version="0.1.0"
)


@app.get("/")
def home():
    return {
        "name": "Twiggy Genie",
        "message": "Your AI-powered food ordering assistant",
        "status": "running"
    }


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "twiggy-genie"
    }
