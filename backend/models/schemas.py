"""Pydantic request and response schemas for the REST API."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class PredictionRequest(BaseModel):
    brand: str = Field(..., min_length=1, max_length=60)
    model: str = Field(..., min_length=1, max_length=80)
    year: int = Field(..., ge=1994, le=2035)
    km_driven: int = Field(..., ge=100, le=600000)
    fuel: Literal["Petrol", "Diesel", "CNG", "LPG"]
    transmission: Literal["Manual", "Automatic"]
    owner: Literal[
        "First Owner",
        "Second Owner",
        "Third Owner",
        "Fourth & Above Owner",
    ]
    seller_type: Literal["Individual", "Dealer", "Trustmark Dealer"]
    mileage_kmpl: Optional[float] = Field(default=None, gt=2.0, le=50.0)
    engine_cc: Optional[float] = Field(default=None, ge=500.0, le=6500.0)
    max_power_bhp: Optional[float] = Field(default=None, ge=25.0, le=800.0)
    seats: Optional[int] = Field(default=None, ge=2, le=14)

    @field_validator("year")
    @classmethod
    def validate_year_not_future(cls, value: int) -> int:
        current_year = datetime.now().year
        if value > current_year:
            raise ValueError(f"Manufacturing year cannot exceed {current_year}")
        return value

    @field_validator("brand", "model")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty")
        return cleaned
