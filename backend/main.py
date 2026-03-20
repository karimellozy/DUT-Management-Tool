"""
main.py — FastAPI application entry point.

Run with:
    uvicorn main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import db_models
from database import engine
from routes.duts import router as duts_router

# Create all tables on startup (idempotent — safe to call every time)
db_models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="DUT Port Management Tool",
    description=(
        "Manage Ports Groups and Stand-Alone Ports on a Hardware Emulator DUT. "
        "Supports dynamic port add/remove and real-time link-load visualization. "
        "Backed by PostgreSQL."
    ),
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(duts_router)


@app.get("/health", tags=["Health"])
def health_check() -> dict:
    return {"status": "ok"}
