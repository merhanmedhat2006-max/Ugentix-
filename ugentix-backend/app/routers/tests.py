"""Tests router."""
import threading

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import current_user
from ..errors import ApiError
from ..models import Simulation, User, new_id
from ..schemas import NewTestRequest
from ai_engine.security import UnsafeTarget, check_url
from ..services.data import get_app
from ..services.runner import start_simulation

router = APIRouter(prefix="/api/tests", tags=["tests"])
_SUBMIT_LOCK = threading.Lock()


def _active_count(db: Session, user: User | None = None) -> int:
    q = select(Simulation).where(Simulation.simulation_status.in_(("queued", "running")))
    if user is not None:
        q = q.where(Simulation.user_id == user.user_id)
    return len(list(db.scalars(q)))


@router.post("", status_code=202)
def submit_test(body: NewTestRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Validates a Test Configuration (INTERFACES.md 2.1), assigns test_id, creates the simulation and starts it."""
    app = get_app(db, user, body.application_id)
    enabled = [a for a in body.test_configuration.selected_agents if a.enabled]
    if not enabled:
        raise ApiError(422, "validation_error", "Select at least one enabled agent.", {"fields": {"selected_agents": "Select at least one enabled agent."}})
    if len({a.agent_id for a in enabled}) != len(enabled):
        raise ApiError(422, "validation_error", "Agent ids must be unique.", {"fields": {"selected_agents": "Agent ids must be unique."}})

    if settings.engine_mode == "real":
        try:
            check_url(body.test_configuration.target_url, settings.allow_private_targets)
        except UnsafeTarget as e:
            raise ApiError(422, "validation_error", str(e), {"fields": {"target_url": str(e)}})

    test_id = new_id("test")
    config = body.test_configuration.model_dump()
    # Capacity check and insert under one lock so two simultaneous submits cannot both pass.
    with _SUBMIT_LOCK:
        own = _active_count(db, user)
        if own >= settings.max_active_simulations_per_user:
            raise ApiError(429, "too_many_simulations",
                           f"You already have {own} simulations running. Wait for one to finish.")
        total = _active_count(db)
        if total >= settings.max_active_simulations:
            raise ApiError(429, "server_busy",
                           "The simulator is at capacity right now (each run drives a real browser). Try again in a few minutes.")
        sim = Simulation(
            user_id=user.user_id, application_id=app.application_id, test_id=test_id, simulation_status="queued",
            engine_mode=settings.engine_mode, test_configuration=config,
            agent_run_status={a["agent_id"]: "waiting" for a in config["selected_agents"] if a["enabled"]},
        )
        db.add(sim)
        db.commit()
    start_simulation(sim.simulation_id)
    return {
        "submission_status": "accepted", "test_id": test_id, "simulation_id": sim.simulation_id, "simulation_started": True,
        "message": ("Simulation started in DEMO mode: results are simulated and the target site was not contacted."
                   if settings.engine_mode == "demo" else "Simulation started."),
    }
