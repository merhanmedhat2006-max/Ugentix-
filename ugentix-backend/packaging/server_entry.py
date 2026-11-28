"""Entry point for the portable Windows build (PyInstaller --onefile).

Runs the FastAPI app in-process and serves the built frontend from FRONTEND_DIST.
Environment comes from ugentix.bat / the user's .env next to the exe.
"""
import os
from pathlib import Path


def _load_dotenv() -> None:
    env = Path(os.environ.get("UGENTIX_ENV_FILE", ".env"))
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_dotenv()
os.environ.setdefault("FRONTEND_DIST", str(Path(__file__).resolve().parent / "frontend"))

import uvicorn  # noqa: E402

from app.main import app  # noqa: E402

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8000")), log_level="info")
