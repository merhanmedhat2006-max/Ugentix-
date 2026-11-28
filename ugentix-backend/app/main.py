import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import init_db
from .errors import register_error_handlers
from .routers import account, applications, auth, reports, simulations, tests
from .services.runner import recover_interrupted

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    n = recover_interrupted()
    if n:
        logging.getLogger("ugentix").warning("Marked %d interrupted simulation(s) as failed.", n)
    if settings.secret_key.startswith("dev-only") or settings.secret_key == "change-me-in-production":
        logging.getLogger("ugentix").warning("SECRET_KEY is the development default. Set a real one before deploying.")
    yield


app = FastAPI(title="UGENTIX Backend", version="0.1.0", lifespan=lifespan,
              description="Backend for the UGENTIX frontend. Engine mode: %s (demo = simulated results)." % settings.engine_mode)
app.add_middleware(CORSMiddleware, allow_origins=list(settings.cors_origins), allow_credentials=False,
                   allow_methods=["*"], allow_headers=["*"])
register_error_handlers(app)
for r in (auth.router, account.router, applications.router, tests.router, simulations.router, reports.router):
    app.include_router(r)


@app.get("/api/health", tags=["meta"])
def health():
    """Liveness + readiness: 200 when the API can reach the database; 503 otherwise."""
    from fastapi.responses import JSONResponse
    from sqlalchemy import text
    from .database import SessionLocal
    db_ok = True
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
    except Exception:
        db_ok = False
    payload = {"status": "ok" if db_ok else "degraded", "engine_mode": settings.engine_mode, "database": "up" if db_ok else "down"}
    return JSONResponse(payload, status_code=200 if db_ok else 503)


@app.get("/api/engine/info", tags=["meta"])
def engine_info():
    """What the AI Engine will use: LLM provider/model (never the key) or the rule-based fallback."""
    from ai_engine.llm.client import LLMConfig
    cfg = LLMConfig.from_env()
    return {
        "engine_mode": settings.engine_mode,
        "allow_private_targets": settings.allow_private_targets,
        "llm": {"mode": "llm" if cfg.ready else "rule_based", "provider": cfg.provider, "model": cfg.model,
                "analysis_model": cfg.analysis_model or cfg.model, "reason": cfg.reason(),
                "max_calls": cfg.max_calls},
    }


# Single-container deployments (e.g. Hugging Face Spaces, portable Windows exe): serve the built
# frontend from the same process. In the compose setup nginx serves the SPA instead and this mount
# simply does not exist. Registered LAST so the catch-all never shadows /api/* routes.
import os as _os
from pathlib import Path as _Path
_frontend_dist = _Path(_os.environ.get("FRONTEND_DIST", "frontend_dist"))
if (_frontend_dist / "index.html").is_file():
    from fastapi.responses import FileResponse

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        file = _frontend_dist / path if path and (_frontend_dist / path).is_file() else _frontend_dist / "index.html"
        return FileResponse(file)
else:
    logging.getLogger("ugentix").warning(
        "No built frontend at %s (index.html missing) - serving API only. The web app will answer 404.",
        _frontend_dist,
    )
