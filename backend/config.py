import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # Fallback aman jika python-dotenv belum terpasang
    load_dotenv = None

BASE_DIR = Path(__file__).resolve().parent

if load_dotenv is not None:
    load_dotenv(BASE_DIR / ".env")


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    """Konfigurasi terpusat berbasis Environment Variables (Twelve-Factor App: Factor III)."""

    APP_NAME = os.environ.get("APP_NAME", "Lacak Fasum Backend API")
    APP_ENV = os.environ.get("APP_ENV", "development").strip().lower()
    DEBUG = _as_bool(os.environ.get("FLASK_DEBUG"), default=(APP_ENV == "development"))

    HOST = os.environ.get("HOST", "0.0.0.0")
    PORT = int(os.environ.get("PORT", "5000"))

    SECRET_KEY = os.environ.get("LACAK_FASUM_SECRET_KEY", "lacak-fasum-dev-secret-key-2026")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = _as_bool(
        os.environ.get("SESSION_COOKIE_SECURE"),
        default=(APP_ENV == "production"),
    )

    CORS_ALLOWED_ORIGINS = [
        o.strip()
        for o in os.environ.get(
            "CORS_ALLOWED_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:8080,https://lacak-fasum-frontend.vercel.app",
        ).split(",")
        if o.strip()
    ]

    DATA_FILE_PATH = os.environ.get(
        "DATA_FILE_PATH",
        str(BASE_DIR / "data" / "store.json"),
    )
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
