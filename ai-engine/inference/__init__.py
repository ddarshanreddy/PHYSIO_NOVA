"""Inference layer — orchestration, session state, engine entry points.

`AnalysisEngine` is the only object the HTTP layer needs: it owns the pose
backend, the catalog and the per-session repetition counters.
"""

from inference.engine import AnalysisEngine, EngineError
from inference.state import SessionState, SessionStore

__all__ = ["AnalysisEngine", "EngineError", "SessionState", "SessionStore"]
