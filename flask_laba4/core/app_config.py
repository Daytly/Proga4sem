from functools import lru_cache

from flask_laba4.config.settings import Settings, get_settings as base_get_settings


class AppConfig:
    def __init__(self, settings: Settings):
        self.settings = settings


@lru_cache()
def get_settings() -> Settings:
    return base_get_settings()


config = AppConfig(get_settings())
