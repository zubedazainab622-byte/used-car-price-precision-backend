"""FastAPI REST endpoints for predictions, analytics, model metrics, and history."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request

from backend.database.db import delete_prediction, list_predictions, save_prediction
from backend.models.schemas import PredictionRequest

router = APIRouter(prefix="/api", tags=["used-car-price-precision"])


@router.get("/health")
def health_check(request: Request) -> dict[str, Any]:
    """Check backend service health and loaded ML model readiness."""
    predictor = getattr(request.app.state, "predictor", None)
    ready = bool(predictor and predictor.is_ready)
    return {
        "status": "ok" if ready else "degraded",
        "model_loaded": ready,
        "best_model": predictor.metrics.get("best_model") if ready else None,
        "dataset_records": (
            predictor.analytics.get("dataset_summary", {}).get("total_clean_records")
            if ready
            else 0
        ),
    }


@router.get("/catalog")
def get_vehicle_catalog(request: Request) -> dict[str, Any]:
    """Return valid car brands, models, fuels, transmissions, and typical specs."""
    predictor = request.app.state.predictor
    return {
        "catalog": predictor.analytics.get("catalog", {}),
        "dataset_summary": predictor.analytics.get("dataset_summary", {}),
    }


@router.post("/predict")
def predict_car_price(payload: PredictionRequest, request: Request) -> dict[str, Any]:
    """Validate car inputs, generate ML prediction, store in SQLite, and return insights."""
    predictor = request.app.state.predictor
    if not predictor or not predictor.is_ready:
        raise HTTPException(status_code=503, detail="ML model is not loaded")

    req_dict = payload.model_dump()
    try:
        result = predictor.predict(req_dict)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Prediction failed: {exc}") from exc

    record_id = save_prediction(req_dict, result)
    return {
        "id": record_id,
        "request": req_dict,
        **result,
    }


@router.get("/models")
def get_model_performance(request: Request) -> dict[str, Any]:
    """Return comparison metrics, actual-vs-predicted points, and residual distribution."""
    predictor = request.app.state.predictor
    if not predictor or not predictor.is_ready:
        raise HTTPException(status_code=503, detail="Model metrics unavailable")
    return predictor.metrics


@router.get("/analytics")
def get_dataset_analytics(request: Request) -> dict[str, Any]:
    """Return real CarDekho dataset analytics for dashboard visualizations."""
    predictor = request.app.state.predictor
    if not predictor or not predictor.is_ready:
        raise HTTPException(status_code=503, detail="Analytics unavailable")
    analytics = dict(predictor.analytics)
    analytics.pop("catalog", None)
    return analytics


@router.get("/history")
def get_prediction_history(limit: int = 100) -> dict[str, Any]:
    """Return previous predictions stored in SQLite."""
    safe_limit = max(1, min(limit, 500))
    items = list_predictions(limit=safe_limit)
    return {"count": len(items), "items": items}


@router.delete("/history/{prediction_id}")
def remove_prediction_history(prediction_id: int) -> dict[str, Any]:
    """Delete a prediction record from SQLite history."""
    deleted = delete_prediction(prediction_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Prediction record not found")
    return {"deleted": True, "id": prediction_id}
