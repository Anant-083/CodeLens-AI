from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api.routes import router


app = FastAPI(
    title="CodeLens-AI",
    description=(
        "AI-assisted Python repository analysis "
        "using Ruff, Bandit, and custom scoring."
    ),
    version="0.1.0",
)

app.include_router(router)

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR),
    name="frontend",
)


@app.get("/app")
def frontend():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/")
def home():
    return {
        "name": "CodeLens-AI",
        "version": "0.1.0",
        "message": "CodeLens-AI API is running!",
        "documentation": "/docs",
    }