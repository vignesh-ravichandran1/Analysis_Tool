import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Investment Analysis Tool"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev_secret_key_for_testing_purposes_only")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./dev_analysis.db")
    SEC_USER_AGENT: str = os.getenv("SEC_USER_AGENT", "InvestmentAnalysisTool contact@domain.com")
    FINNHUB_API_KEY: str = os.getenv("FINNHUB_API_KEY", "")

    class Config:
        case_sensitive = True

settings = Settings()
