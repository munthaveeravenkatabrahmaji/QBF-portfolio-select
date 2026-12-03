"""
QBF Intelligence Platform - Core Configuration
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/qbf_platform"

    # Security
    JWT_SECRET: str = "dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Redis
    REDIS_URL: Optional[str] = None

    # CORS
    API_URL: str = "http://localhost:8000"
    FRONTEND_URL: str = "http://localhost:5173"

    # Solvers
    DEPQBF_PATH: str = "depqbf"
    CAQE_PATH: str = "caqe"
    CADET_PATH: str = "cadet"
    SOLVER_TIMEOUT: int = 60
    MAX_UPLOAD_SIZE: int = 10485760  # 10 MB

    # ML
    ML_MODELS_DIR: str = "../ml/models"
    ML_DATA_DIR: str = "../ml/data"

    # Certificates
    CERTIFICATES_DIR: str = "../certificates/store"

    # Logging
    LOG_LEVEL: str = "INFO"


settings = Settings()
