import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")


class Settings:
    """Read lazily from env so tests can override."""

    @property
    def supabase_url(self) -> str:
        return os.getenv("SUPABASE_URL", "").rstrip("/")

    @property
    def supabase_key(self) -> str:
        return os.getenv("SUPABASE_SERVICE_KEY", "")

    @property
    def ml_url(self) -> str:
        return os.getenv("ML_SERVICE_URL", "http://127.0.0.1:8000").rstrip("/")

    @property
    def ml_secret(self) -> str:
        return os.getenv("ML_SHARED_SECRET", "")

    @property
    def default_session_minutes(self) -> int:
        return int(os.getenv("DEFAULT_SESSION_MINUTES", "45"))

    @property
    def dev_mode(self) -> bool:
        return os.getenv("DEV_MODE", "false").lower() in {"1", "true", "yes"}

    @property
    def dev_user_id(self) -> str:
        return os.getenv("DEV_USER_ID", "00000000-0000-0000-0000-000000000001")

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:8081").split(",") if o.strip()]

    @property
    def data_dir(self) -> Path:
        return Path(os.getenv("PLAN_DATA_DIR", BACKEND_DIR / "data" / "plans"))


settings = Settings()
