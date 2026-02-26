from datetime import datetime
from pydantic import BaseModel, Field


class CityEnvironmentalData(BaseModel):
    city: str
    aqi: float = Field(..., ge=0)
    temperature: float
    humidity: float = Field(..., ge=0, le=100)
    wind_speed: float = Field(..., ge=0)
    risk_score: float = Field(..., ge=0, le=100)
    trend: str
    updated_at: datetime


class Alert(BaseModel):
    city: str
    type: str
    severity: str
    message: str
    timestamp: datetime


class CopilotRequest(BaseModel):
    question: str
    city: str | None = None


class CopilotResponse(BaseModel):
    answer: str
    sources: list[str] = []


class TrendPoint(BaseModel):
    timestamp: datetime
    aqi: float
    temperature: float
    risk_score: float


class CityTrend(BaseModel):
    city: str
    points: list[TrendPoint]
