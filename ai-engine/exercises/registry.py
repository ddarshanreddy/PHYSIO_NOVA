"""Exercise catalog loading, validation and lookup.

The catalog is YAML on disk (one file per exercise) so clinicians and engineers
can edit thresholds without touching code, and so files can carry comments
explaining which numbers still need validation.

Lookup rules for a caller-supplied ``exerciseId``:
  1. treated as an engine catalog ``key`` if it matches one;
  2. otherwise looked up in ``exercises/id_map.json`` (backend UUID -> key) —
     that file is intentionally empty at first because the backend mints
     ``Exercise.id`` values per database and the engine must not hardcode them;
  3. otherwise unresolved — the engine reports ``exerciseRecognized: false``
     and an UNCERTAIN verdict instead of guessing.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional

import yaml

from core.config import Settings, get_settings
from core.logging import get_logger
from exercises.schema import ExerciseDefinition

log = get_logger("exercises")


class CatalogError(RuntimeError):
    """Raised when the exercise catalog cannot be loaded or fails validation."""


class ExerciseRegistry:
    """Immutable, validated view of the exercise catalog."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self._settings = settings or get_settings()
        self._exercises: Dict[str, ExerciseDefinition] = {}
        self._id_map: Dict[str, str] = {}
        self._load_error: Optional[str] = None

    # -- loading -----------------------------------------------------------

    @property
    def load_error(self) -> Optional[str]:
        return self._load_error

    @property
    def is_loaded(self) -> bool:
        return bool(self._exercises)

    def load(self, directory: Optional[Path] = None) -> "ExerciseRegistry":
        """Load and validate every ``*.yml`` / ``*.yaml`` file in ``directory``."""
        directory = Path(directory or self._settings.CATALOG_DIR)
        if not directory.exists():
            self._load_error = f"Catalog directory not found: {directory}"
            raise CatalogError(self._load_error)

        files = sorted(
            [*directory.glob("*.yml"), *directory.glob("*.yaml")],
            key=lambda p: p.name,
        )
        if not files:
            self._load_error = f"No exercise YAML files found in {directory}"
            raise CatalogError(self._load_error)

        loaded: Dict[str, ExerciseDefinition] = {}
        errors: List[str] = []
        for path in files:
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
                if not isinstance(raw, dict):
                    raise ValueError("top-level YAML value must be a mapping")
                definition = ExerciseDefinition.model_validate(raw)
            except Exception as exc:
                errors.append(f"{path.name}: {exc}")
                continue
            if definition.key in loaded:
                errors.append(f"{path.name}: duplicate exercise key {definition.key!r}")
                continue
            loaded[definition.key] = definition

        if errors:
            self._load_error = " | ".join(errors)
            raise CatalogError(self._load_error)

        self._exercises = loaded
        self._load_error = None
        self._load_id_map()
        log.info("Loaded %d exercise definitions from %s", len(loaded), directory)
        return self

    def _load_id_map(self) -> None:
        self._id_map = {}
        path = Path(self._settings.ID_MAP_PATH)
        if not path.exists():
            return
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            log.warning("Ignoring unreadable id map %s: %s", path, exc)
            return
        if not isinstance(raw, dict):
            log.warning("Ignoring id map %s: expected a JSON object", path)
            return
        # Silently drop entries that point at unknown keys so a stale map from an
        # older catalog can never crash an analysis.
        self._id_map = {
            str(uuid): str(key)
            for uuid, key in raw.items()
            if str(key) in self._exercises
        }

    # -- lookup -------------------------------------------------------------

    def get(self, key: str) -> Optional[ExerciseDefinition]:
        return self._exercises.get(key)

    def all(self) -> List[ExerciseDefinition]:
        return sorted(self._exercises.values(), key=lambda e: e.key)

    def keys(self) -> List[str]:
        return sorted(self._exercises)

    def __len__(self) -> int:
        return len(self._exercises)

    def __contains__(self, key: object) -> bool:
        return key in self._exercises

    def resolve(self, exercise_id: Optional[str] = None, exercise_key: Optional[str] = None) -> Optional[ExerciseDefinition]:
        """Map caller input to a catalog entry, or None when it cannot be mapped."""
        if exercise_key:
            return self.get(exercise_key)
        if not exercise_id:
            return None
        direct = self.get(exercise_id)
        if direct is not None:
            return direct
        mapped = self._id_map.get(exercise_id)
        if mapped:
            return self.get(mapped)
        # Support frontend demo IDs (ex-1..ex-10) and exact exercise titles
        demo_map = {
            "ex-1": "chin_tucks",
            "ex-2": "pelvic_tilts",
            "ex-3": "straight_leg_raises",
            "ex-4": "pendulum_exercise",
            "ex-5": "ankle_alphabet",
            "ex-6": "wrist_extensor_stretch",
            "ex-7": "piriformis_stretch",
            "ex-8": "wall_angels",
            "ex-9": "towel_stretch",
            "ex-10": "side_leg_raises",
        }
        if exercise_id in demo_map:
            return self.get(demo_map[exercise_id])
        lowered = exercise_id.strip().lower()
        for definition in self._exercises.values():
            if definition.name.lower() == lowered or (
                definition.backend_exercise_title
                and definition.backend_exercise_title.lower() == lowered
            ):
                return definition
        return None

    def resolve_by_backend_ids(
        self, condition_name: str, exercise_title: str
    ) -> Optional[ExerciseDefinition]:
        """Match on the exact strings the backend seed script writes."""
        for definition in self._exercises.values():
            if (
                definition.backend_condition_name == condition_name
                and definition.backend_exercise_title == exercise_title
            ):
                return definition
        return None

    @property
    def id_map(self) -> Dict[str, str]:
        return dict(self._id_map)


def load_registry(settings: Optional[Settings] = None) -> ExerciseRegistry:
    return ExerciseRegistry(settings).load()
