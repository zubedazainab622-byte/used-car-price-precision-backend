"""SQLite persistence layer for prediction history."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DB_PATH = Path(os.getenv("DB_PATH", str(Path(__file__).resolve().parent / "predictions.db")))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create predictions table if it does not already exist."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS prediction_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                brand TEXT NOT NULL,
                model TEXT NOT NULL,
                year INTEGER NOT NULL,
                km_driven INTEGER NOT NULL,
                fuel TEXT NOT NULL,
                transmission TEXT NOT NULL,
                owner TEXT NOT NULL,
                seller_type TEXT NOT NULL,
                mileage_kmpl REAL,
                engine_cc REAL,
                max_power_bhp REAL,
                seats INTEGER,
                predicted_price REAL NOT NULL,
                ci_low REAL NOT NULL,
                ci_high REAL NOT NULL,
                model_used TEXT NOT NULL,
                full_response_json TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_prediction(request_data: dict[str, Any], result: dict[str, Any]) -> int:
    """Persist a completed prediction and its explanation payload to SQLite."""
    specs = result.get("specs_used", {})
    ci = result.get("confidence_interval", {})
    now_iso = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO prediction_history (
                created_at, brand, model, year, km_driven, fuel, transmission,
                owner, seller_type, mileage_kmpl, engine_cc, max_power_bhp, seats,
                predicted_price, ci_low, ci_high, model_used, full_response_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                now_iso,
                request_data["brand"],
                request_data["model"],
                int(request_data["year"]),
                int(request_data["km_driven"]),
                request_data["fuel"],
                request_data["transmission"],
                request_data["owner"],
                request_data["seller_type"],
                specs.get("mileage_kmpl"),
                specs.get("engine_cc"),
                specs.get("max_power_bhp"),
                specs.get("seats"),
                float(result["predicted_price"]),
                float(ci.get("low", result["predicted_price"])),
                float(ci.get("high", result["predicted_price"])),
                str(result.get("model_used", "Unknown")),
                json.dumps({"request": request_data, "result": result}),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_predictions(limit: int = 100) -> list[dict[str, Any]]:
    """Retrieve stored prediction records ordered newest first."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, created_at, brand, model, year, km_driven, fuel, transmission,
                   owner, seller_type, mileage_kmpl, engine_cc, max_power_bhp, seats,
                   predicted_price, ci_low, ci_high, model_used, full_response_json
            FROM prediction_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        try:
            item["details"] = json.loads(item.pop("full_response_json"))
        except Exception:
            item["details"] = None
            item.pop("full_response_json", None)
        items.append(item)
    return items


def delete_prediction(prediction_id: int) -> bool:
    """Delete a single prediction record by ID."""
    with get_connection() as conn:
        cur = conn.execute(
            "DELETE FROM prediction_history WHERE id = ?", (prediction_id,)
        )
        conn.commit()
        return cur.rowcount > 0
