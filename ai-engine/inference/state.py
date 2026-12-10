"""Session state: repetition counters and smoothed signals, keyed by sessionId.

The backend forwards ``sessionId`` on multipart analyses and patients stream
frames over the WebSocket, so the counter has to survive between requests.
State lives in memory only — it is disposable by design. A restarted engine
loses counts rather than persisting a number that might disagree with the
backend's own ``exercise_sessions``, which stays the source of truth for what
the patient actually completed.
"""

from __future__ import annotations

import threading
import time
from collections import Counter, OrderedDict, deque
from dataclasses import dataclass, field
from typing import Deque, Dict, Optional, Tuple

from analysis.repetition import RepetitionState
from features.angles import ema_smooth

__all__ = ["SessionState", "SessionStore"]


@dataclass
class SessionState:
    session_id: str
    exercise_key: str
    repetition: RepetitionState
    smoothed: Dict[str, float] = field(default_factory=dict)
    prediction_window: Deque[Tuple[str, float]] = field(default_factory=lambda: deque(maxlen=6))
    confirmed_exercise: Optional[str] = None
    frame_count: int = 0
    created_at: float = field(default_factory=time.monotonic)
    last_seen: float = field(default_factory=time.monotonic)

    def touch(self) -> None:
        self.last_seen = time.monotonic()

    def smooth(self, angle_key: str, value: float, alpha: float) -> float:
        """EMA-smooth one signal so landmark jitter cannot flip a phase band."""
        smoothed = ema_smooth(self.smoothed.get(angle_key), value, alpha)
        self.smoothed[angle_key] = smoothed
        return smoothed

    def smooth_prediction(
        self, label: str, confidence: float, min_votes: int = 2, min_confidence: float = 0.20
    ) -> Tuple[str, float]:
        """Stabilize PKL exercise classification across consecutive frames."""
        if confidence >= min_confidence:
            self.prediction_window.append((label, confidence))
        if not self.prediction_window:
            return ("Detecting Exercise...", confidence)
        counts = Counter(lbl for lbl, _ in self.prediction_window)
        top_label, top_count = counts.most_common(1)[0]
        if top_count >= min_votes:
            self.confirmed_exercise = top_label
        if self.confirmed_exercise is None:
            return ("Detecting Exercise...", confidence)
        confs = [c for lbl, c in self.prediction_window if lbl == self.confirmed_exercise]
        avg_conf = sum(confs) / len(confs) if confs else confidence
        return (self.confirmed_exercise, round(avg_conf, 4))


class SessionStore:
    """Bounded, TTL-expired mapping of sessionId -> SessionState.

    Capped because the engine has no authentication of its own and sits behind
    the backend; without a cap a stream of unknown session ids would be a
    trivial memory-exhaustion vector.
    """

    def __init__(self, ttl_seconds: float = 3600.0, max_sessions: int = 500) -> None:
        self._ttl = float(ttl_seconds)
        self._max = int(max_sessions)
        self._lock = threading.Lock()
        self._items: "OrderedDict[str, SessionState]" = OrderedDict()

    def get(self, session_id: str) -> Optional[SessionState]:
        with self._lock:
            self._purge_locked()
            state = self._items.get(session_id)
            if state is None:
                return None
            state.touch()
            self._items.move_to_end(session_id)
            return state

    def get_or_create(self, session_id: str, exercise_key: str) -> SessionState:
        with self._lock:
            self._purge_locked()
            state = self._items.get(session_id)
            if state is not None:
                # A session reused for a different exercise starts fresh —
                # counting two exercises into one total would be wrong.
                if state.exercise_key != exercise_key:
                    state = None
                else:
                    state.touch()
                    self._items.move_to_end(session_id)
                    return state
            if state is None:
                state = SessionState(
                    session_id=session_id,
                    exercise_key=exercise_key,
                    repetition=RepetitionState(exercise_key=exercise_key),
                )
                self._items[session_id] = state
                while len(self._items) > self._max:
                    self._items.popitem(last=False)
            return state

    def drop(self, session_id: str) -> None:
        with self._lock:
            self._items.pop(session_id, None)

    def clear(self) -> None:
        with self._lock:
            self._items.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._items)

    def _purge_locked(self) -> None:
        now = time.monotonic()
        expired = [k for k, v in self._items.items() if now - v.last_seen > self._ttl]
        for key in expired:
            del self._items[key]
