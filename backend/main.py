from fastapi import FastAPI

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


@app.get("/")
def home():
    return {
        "name": "CodeLens-AI",
        "version": "0.1.0",
        "message": "CodeLens-AI API is running!",
        "documentation": "/docs",
    }