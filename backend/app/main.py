from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.incidents import router as incidents_router
from app.api.response import router as response_router
from app.api.risk import router as risk_router

app = FastAPI(
    title="SENTINEL AI API",
    description="Backend API for the SENTINEL AI urban flash-flood decision-support system.",
    version="0.1.0",
)

app.include_router(incidents_router)
app.include_router(risk_router)
app.include_router(response_router)

# Allow the deployed Cloudflare Pages frontend and local React + Vite dev server to communicate with FastAPI.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://sentinel-ai-bpm.pages.dev",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    """Simple health check endpoint to verify the backend is running."""
    return {"status": "ok"}
