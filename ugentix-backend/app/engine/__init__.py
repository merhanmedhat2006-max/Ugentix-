from ..config import settings
from .base import EventSink, SimulationEngine
from .demo import DemoEngine, RECOMMENDATIONS as _DEMO_RECOMMENDATIONS

RECOMMENDATIONS = dict(_DEMO_RECOMMENDATIONS)
try:  # the real engine ships its own recommendation texts
    from ai_engine.detector import RECOMMENDATIONS as _REAL
    RECOMMENDATIONS.update(_REAL)
except ImportError:  # pragma: no cover
    pass


def get_engine() -> SimulationEngine:
    """Select the engine with ENGINE_MODE: "real" (Playwright AI agents, default) or "demo" (simulated results)."""
    if settings.engine_mode == "demo":
        return DemoEngine(step_delay=settings.demo_step_delay)
    if settings.engine_mode == "real":
        from ai_engine import RealEngine
        return RealEngine(allow_private=settings.allow_private_targets)
    raise RuntimeError(f"ENGINE_MODE={settings.engine_mode!r} is not implemented. Use 'real' or 'demo'.")


__all__ = ["get_engine", "EventSink", "SimulationEngine", "DemoEngine", "RECOMMENDATIONS"]
