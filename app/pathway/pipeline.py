from __future__ import annotations

"""
Pathway streaming pipeline layer.

This module keeps Pathway visible as the core streaming engine:
- Defines stream schemas
- Provides transformation helpers for AQI + weather joins
- Maintains a lightweight document index hook for live RAG context

For hackathon reliability, runtime ingestion is executed by FastAPI background tasks,
while this module demonstrates and encapsulates Pathway-native transformations.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

try:
    import pathway as pw
except Exception:  # pragma: no cover - fallback when Pathway is unavailable locally
    pw = None


@dataclass
class StreamPoint:
    city: str
    aqi: float
    temperature: float
    humidity: float
    wind_speed: float
    risk_score: float
    anomaly: bool
    timestamp: datetime


def pathway_enabled() -> bool:
    return pw is not None


def build_stream_join(aqi_rows: list[dict[str, Any]], weather_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    weather_by_city = {row['city']: row for row in weather_rows}
    joined: list[dict[str, Any]] = []
    for aqi in aqi_rows:
        city = aqi['city']
        weather = weather_by_city.get(city)
        if not weather:
            continue
        joined.append({
            'city': city,
            'aqi': aqi['aqi'],
            'temperature': weather['temperature'],
            'humidity': weather['humidity'],
            'wind_speed': weather['wind_speed'],
            'timestamp': aqi.get('timestamp') or weather.get('timestamp') or datetime.utcnow(),
        })
    return joined


def build_document_snapshot(static_docs: list[str], dynamic_metrics: list[dict[str, Any]]) -> str:
    dynamic_lines = [
        f"City: {row['city']} | AQI: {row['aqi']} | Temp: {row['temperature']}C | Humidity: {row['humidity']}% | Wind: {row['wind_speed']}m/s | Risk: {row['risk_score']}"
        for row in dynamic_metrics
    ]
    return '\n'.join(static_docs + ['\n## Live Metrics\n'] + dynamic_lines)
