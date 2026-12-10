"""FastAPI application entrypoint for Used Car Price Precision."""

from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if (PROJECT_ROOT / "ml").exists() and str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
elif str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from backend.database.db import init_db
from backend.routes.api import router as api_router
from ml.predict import PricePredictor


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    app.state.predictor = PricePredictor()
    yield


app = FastAPI(
    title="Used Car Price Precision API",
    description="End-to-end Machine Learning resale valuation and analytics API",
    version="1.0.0",
    lifespan=lifespan,
)

extra_origins = [
    o.strip() for o in os.getenv("ALLOWED_ORIGINS", "").split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        *extra_origins,
    ],
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "project": "Used Car Price Precision",
        "tagline": "Smarter Predictions. Better Car Deals.",
        "docs": "/docs",
        "health": "/api/health",
    }
