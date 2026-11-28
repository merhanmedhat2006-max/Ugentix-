"""Settings read from environment variables (and an optional .env file)."""
import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv() -> None:
    path = Path(".env")
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()


def _bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    database_url: str = os.environ.get("DATABASE_URL", "sqlite:///./ugentix.db")
    secret_key: str = os.environ.get("SECRET_KEY", "dev-only-secret-change-me")
    cors_origins: tuple = tuple(
        o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()
    )
    engine_mode: str = os.environ.get("ENGINE_MODE", "real")
    demo_step_delay: float = float(os.environ.get("DEMO_STEP_DELAY_SECONDS", "0.6"))
    allow_private_targets: bool = _bool("ALLOW_PRIVATE_TARGETS", False)
    expose_reset_token: bool = _bool("EXPOSE_RESET_TOKEN", False)
    max_active_simulations: int = int(os.environ.get("MAX_ACTIVE_SIMULATIONS", "2"))  # process-wide (one browser per run)
    max_active_simulations_per_user: int = int(os.environ.get("MAX_ACTIVE_SIMULATIONS_PER_USER", "5"))
    signup_invite_code: str = os.environ.get("SIGNUP_INVITE_CODE", "").strip()  # when set, signup requires this code
    access_token_hours: int = 24
    remember_me_days: int = 30
    reset_token_minutes: int = 30


settings = Settings()
