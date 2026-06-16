"""FastAPI application setup."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.routes import router

def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(title="agent-one", version="0.1.0")

    # CORS for Tauri (critical!)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:1420", "tauri://localhost"],  # Tauri dev and prod
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include routes
    app.include_router(router)

    return app

app = create_app()

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "agent-one"}
