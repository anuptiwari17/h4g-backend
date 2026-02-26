from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


ENV_FILE_PATH = Path(__file__).resolve().parents[1] / '.env'


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ENV_FILE_PATH), env_file_encoding='utf-8', extra='ignore')

    environment: str = 'development'
    api_host: str = '0.0.0.0'
    api_port: int = 8000

    poll_interval_seconds: int = 60
    trend_window_hours: int = 24

    openaq_api_key: str = ''
    openaq_base_url: str = 'https://api.openaq.org/v3'

    openweather_api_key: str = ''
    openweather_base_url: str = 'https://api.openweathermap.org/data/2.5'

    groq_api_key: str = ''
    groq_model: str = 'llama-3.3-70b-versatile'

    monitored_cities: str = 'Delhi,Mumbai,Bengaluru,Chennai,Hyderabad,Pune,Kolkata'

    @property
    def city_list(self) -> list[str]:
        return [city.strip() for city in self.monitored_cities.split(',') if city.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
