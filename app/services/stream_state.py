from __future__ import annotations

import asyncio
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.config import get_settings
from app.models.schemas import Alert, CityEnvironmentalData, CityTrend, TrendPoint
from app.pathway.pipeline import build_document_snapshot, build_stream_join
from app.rag.live_rag import LiveRAGEngine
from app.rag.prompting import build_user_prompt
from app.services.external_clients import fetch_air_quality, fetch_weather
from app.services.groq_client import complete_with_groq
from app.services.risk import aqi_trend, compute_risk_score, detect_spike


settings = get_settings()


class StreamState:
    def __init__(self) -> None:
        self.latest_by_city: dict[str, CityEnvironmentalData] = {}
        self.alerts: deque[Alert] = deque(maxlen=300)
        self.history: dict[str, deque[TrendPoint]] = defaultdict(lambda: deque(maxlen=24 * 120))
        self.aqi_series: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=200))
        self.static_docs = self._load_static_docs()
        docs_dir = Path(__file__).resolve().parents[1] / 'rag' / 'docs'
        self.rag_engine = LiveRAGEngine(docs_dir=docs_dir)
        self.rag_engine.build_pathway_store()
        self._lock = asyncio.Lock()

    def _load_static_docs(self) -> list[str]:
        docs_dir = Path(__file__).resolve().parents[1] / 'rag' / 'docs'
        docs: list[str] = []
        for path in docs_dir.glob('*.md'):
            docs.append(path.read_text(encoding='utf-8'))
        return docs

    async def ingest_once(self) -> None:
        cities = settings.city_list
        aqi_rows = []
        weather_rows = []
        now = datetime.now(timezone.utc)

        for city in cities:
            air = await fetch_air_quality(city)
            weather = await fetch_weather(city)
            aqi_rows.append({'city': city, 'aqi': air['aqi'], 'timestamp': now})
            weather_rows.append({'city': city, **weather, 'timestamp': now})

        joined = build_stream_join(aqi_rows, weather_rows)

        async with self._lock:
            for row in joined:
                city = row['city']
                aqi = float(row['aqi'])
                self.aqi_series[city].append(aqi)
                anomaly, z_score = detect_spike(self.aqi_series[city], aqi)
                risk_score = compute_risk_score(
                    aqi=aqi,
                    temperature=float(row['temperature']),
                    wind_speed=float(row['wind_speed']),
                    anomaly=anomaly,
                )
                trend = aqi_trend(self.aqi_series[city])

                city_row = CityEnvironmentalData(
                    city=city,
                    aqi=aqi,
                    temperature=float(row['temperature']),
                    humidity=float(row['humidity']),
                    wind_speed=float(row['wind_speed']),
                    risk_score=risk_score,
                    trend=trend,
                    updated_at=now,
                )
                self.latest_by_city[city] = city_row
                self.history[city].append(
                    TrendPoint(timestamp=now, aqi=aqi, temperature=city_row.temperature, risk_score=risk_score)
                )

                if anomaly:
                    self.alerts.appendleft(
                        Alert(
                            city=city,
                            type='pollution_spike',
                            severity='high' if z_score > 3 else 'medium',
                            message=f'AQI spike detected (z-score {z_score}).',
                            timestamp=now,
                        )
                    )

                if city_row.temperature >= 40:
                    self.alerts.appendleft(
                        Alert(
                            city=city,
                            type='extreme_heat',
                            severity='high',
                            message='Extreme heat risk. Limit outdoor exposure.',
                            timestamp=now,
                        )
                    )

            self._trim_history()

    def _trim_history(self) -> None:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=settings.trend_window_hours)
        for city, points in self.history.items():
            while points and points[0].timestamp < cutoff:
                points.popleft()

    async def run_polling_loop(self) -> None:
        # Real-time polling loop that keeps the dashboard and copilot context live.
        while True:
            try:
                await self.ingest_once()
            except Exception:
                pass
            await asyncio.sleep(settings.poll_interval_seconds)

    async def list_cities(self) -> list[str]:
        async with self._lock:
            return sorted(self.latest_by_city.keys() or settings.city_list)

    async def get_live_data(self) -> list[CityEnvironmentalData]:
        async with self._lock:
            return sorted(self.latest_by_city.values(), key=lambda row: row.city)

    async def get_alerts(self) -> list[Alert]:
        async with self._lock:
            return list(self.alerts)[:50]

    async def get_trends(self) -> list[CityTrend]:
        async with self._lock:
            return [CityTrend(city=city, points=list(points)) for city, points in self.history.items()]

    async def copilot_answer(self, question: str, city: str | None) -> tuple[str, list[str]]:
        async with self._lock:
            dynamic_rows = [
                {
                    'city': row.city,
                    'aqi': row.aqi,
                    'temperature': row.temperature,
                    'humidity': row.humidity,
                    'wind_speed': row.wind_speed,
                    'risk_score': row.risk_score,
                }
                for row in self.latest_by_city.values()
            ]

        # Merge static guideline docs with dynamic streaming metrics for live RAG.
        live_context = build_document_snapshot(self.static_docs, dynamic_rows)
        retrieved_context = self.rag_engine.retrieve(question=question, live_context=live_context, top_k=3)
        prompt = build_user_prompt(question=question, city=city, context=retrieved_context)
        answer = complete_with_groq(prompt)
        return answer, ['who_aqi_guidelines.md', 'pollution_health_guidelines.md', 'disaster_safety.md']


stream_state = StreamState()
