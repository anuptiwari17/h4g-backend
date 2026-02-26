from __future__ import annotations

import math
from collections import deque
from statistics import mean, pstdev


def compute_risk_score(aqi: float, temperature: float, wind_speed: float, anomaly: bool) -> float:
    aqi_component = min(60.0, (aqi / 300.0) * 60.0)
    temp_component = min(20.0, max(0.0, ((temperature - 20.0) / 25.0) * 20.0))
    wind_component = min(10.0, max(0.0, ((8.0 - wind_speed) / 8.0) * 10.0))
    anomaly_component = 10.0 if anomaly else 0.0
    return round(min(100.0, aqi_component + temp_component + wind_component + anomaly_component), 2)


def aqi_trend(history: deque[float]) -> str:
    if len(history) < 3:
        return 'stable'
    recent = list(history)[-3:]
    if recent[-1] > recent[0] + 5:
        return 'up'
    if recent[-1] < recent[0] - 5:
        return 'down'
    return 'stable'


def detect_spike(history: deque[float], current: float, threshold: float = 2.0) -> tuple[bool, float]:
    if len(history) < 5:
        return False, 0.0
    values = list(history)
    sigma = pstdev(values)
    if math.isclose(sigma, 0.0):
        return False, 0.0
    z_score = (current - mean(values)) / sigma
    return z_score >= threshold, round(z_score, 2)
