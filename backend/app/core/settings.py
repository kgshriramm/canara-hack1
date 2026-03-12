from functools import lru_cache
import os
from urllib.parse import quote_plus

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


def _env_list(key: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.getenv(key, default).split(",") if item.strip()]


def _to_bool(value: str | None, default: bool = True) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    app_name: str = os.getenv("APP_NAME", "upi-scam-guard")
    app_env: str = os.getenv("APP_ENV", "dev")
    api_prefix: str = os.getenv("API_PREFIX", "/api/v1")

    trusted_payment_domains: list[str] = _env_list("TRUSTED_PAYMENT_DOMAINS")
    verified_merchant_upi_ids: list[str] = _env_list(
        "VERIFIED_MERCHANT_UPI_IDS", "shop@oksbi,mall@okicici"
    )
    known_personal_upi_ids: list[str] = _env_list(
        "KNOWN_PERSONAL_UPI_IDS", "friend@oksbi,mom@okhdfcbank"
    )
    suspicious_note_keywords: list[str] = _env_list(
        "SUSPICIOUS_NOTE_KEYWORDS",
        "refund,otp,verification,urgent,kyc,claim prize,account unblock",
    )

    database_url: str = os.getenv("DATABASE_URL", "")
    db_host: str = os.getenv("DB_HOST", "")
    db_port: int = int(os.getenv("DB_PORT", "6543"))
    db_user: str = os.getenv("DB_USER", "")
    db_password: str = os.getenv("DB_PASSWORD", "")
    db_name: str = os.getenv("DB_NAME", "postgres")
    db_ssl: bool = _to_bool(os.getenv("DB_SSL"), default=True)
    cors_origin: list[str] = _env_list("CORS_ORIGIN")

    embedding_dim: int = int(os.getenv("EMBEDDING_DIM", "64"))
    vector_top_k: int = int(os.getenv("VECTOR_TOP_K", "3"))

    @property
    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url

        if not (self.db_host and self.db_user and self.db_name):
            return ""

        password = quote_plus(self.db_password)
        sslmode = "require" if self.db_ssl else "disable"
        return (
            f"postgresql+psycopg://{self.db_user}:{password}@"
            f"{self.db_host}:{self.db_port}/{self.db_name}?sslmode={sslmode}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
