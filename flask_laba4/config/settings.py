from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    ENV: Literal["dev", "test", "prod"]
    DATABASE_URL: str
    DEBUG: bool

    LOG_LEVEL: str
    LOG_FILE: str
    LOG_TO_CONSOLE: bool
    LOG_FORMAT: str
    LOG_DATE_FORMAT: str

    class Config:
        env_file: str = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    import os
    from dotenv import load_dotenv

    env = os.getenv("ENV", "dev")
    dotenv_file = f".env.{env}" if env != "dev" else ".env"
    load_dotenv(dotenv_file)

    return Settings()
