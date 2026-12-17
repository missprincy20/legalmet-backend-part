
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "LegalMet AI"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str

    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DEBUG: bool = True

    # OCR Image Upload Settings
    MAX_IMAGE_SIZE_MB: int = 10
    UPLOAD_DIR: str = "app/uploads"
    TESSERACT_CMD: str | None = None
    ALLOWED_IMAGE_TYPES: tuple = (
        "image/jpeg",
        "image/png",
        "image/webp"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
