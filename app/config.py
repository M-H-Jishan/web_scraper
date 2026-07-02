from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    MAX_RETRIES: int = 3
    DEFAULT_TIMEOUT: int = 30
    OUTPUT_DIR: str = "output"
    RATE_LIMIT_PER_MINUTE: int = 20
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
