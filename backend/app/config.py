"""Uygulama ayarlari.

Ortam degiskenleri `.env` dosyasindan okunur. Hotelbeds anahtarlari bos ise
uygulama otomatik olarak demo (mock) modda calisir.
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    hotelbeds_api_key: str = ""
    hotelbeds_secret: str = ""
    hotelbeds_base_url: str = "https://api.test.hotelbeds.com"
    min_rooms: int = 10
    default_currency: str = "EUR"

    @property
    def demo_mode(self) -> bool:
        """Anahtarlar tanimli degilse demo (mock) modda calisiriz."""
        return not (self.hotelbeds_api_key and self.hotelbeds_secret)


@lru_cache
def get_settings() -> Settings:
    return Settings()
