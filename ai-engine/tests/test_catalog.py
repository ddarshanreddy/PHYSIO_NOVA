"""Catalog integrity: the 10 shipped exercises must load, validate and match
the backend's seeded condition/exercise strings exactly."""

import pathlib
import re

import pytest

from schemas.landmarks import is_valid_landmark

SEED_PATH = pathlib.Path(__file__).resolve().parents[2] / "backend" / "app" / "seed.py"


def _backend_pairs():
    source = SEED_PATH.read_text(encoding="utf-8")
    names = re.findall(r'"name":\s*"([^"]+)"', source)
    titles = re.findall(r'"title":\s*"([^"]+)"', source)
    return list(zip(names, titles))


def test_catalog_loads_ten_exercises(catalog):
    assert len(catalog) == 10
    assert catalog.load_error is None


def test_every_backend_seed_pair_resolves(catalog):
    """The engine must answer for exactly the exercises the backend prescribes."""
    pairs = _backend_pairs()
    assert len(pairs) == 10
    for condition, title in pairs:
        definition = catalog.resolve_by_backend_ids(condition, title)
        assert definition is not None, f"engine has no entry for {condition!r} / {title!r}"
        assert definition.enabled


def test_every_condition_is_covered_exactly_once(catalog):
    matched_keys = {
        catalog.resolve_by_backend_ids(c, t).key for c, t in _backend_pairs()
    }
    assert matched_keys == set(catalog.keys())


def test_no_threshold_is_claimed_validated(catalog):
    """Every shipped threshold is a placeholder until a clinician signs it off."""
    for definition in catalog.all():
        assert not definition.thresholds_validated, definition.key
        assert definition.validation.status == "requires_clinical_validation"


def test_all_referenced_landmarks_exist(catalog):
    for definition in catalog.all():
        for name in list(definition.required_landmarks) + list(definition.optional_landmarks):
            assert is_valid_landmark(name), f"{definition.key}: {name}"
        for spec in definition.angles:
            for point in spec.points:
                assert is_valid_landmark(point), f"{definition.key}: {point}"
        for spec in definition.distances:
            for point in spec.points:
                assert is_valid_landmark(point), f"{definition.key}: {point}"


def test_phase_bands_are_not_silently_empty(catalog):
    for definition in catalog.all():
        assert definition.phases, definition.key
        for phase in definition.phases:
            assert phase.min is not None or phase.max is not None


def test_exercises_that_cannot_be_counted_declare_none(catalog):
    """Static stretches and the alphabet must not be forced into a rep counter."""
    for key in ("ankle_alphabet", "piriformis_stretch", "towel_stretch",
                "wrist_extensor_stretch"):
        assert catalog.get(key).repetition.mode == "none"


def test_towel_stretch_declares_its_unobservable_criterion(catalog):
    """The one exercise the camera genuinely cannot score must say so."""
    definition = catalog.get("towel_stretch")
    kinds = {rule.kind for rule in definition.rules}
    assert "unobservable" in kinds
    unobservable = [r for r in definition.rules if r.kind == "unobservable"]
    assert unobservable and all(r.deviation_message for r in unobservable)


def test_id_map_ships_empty_and_registry_tolerates_it(catalog):
    assert catalog.id_map == {}
    # A UUID the backend mints must not resolve — no guessing.
    assert catalog.resolve(exercise_id="00000000-0000-0000-0000-000000000000") is None
    # The stable engine key, by contrast, must.
    assert catalog.resolve(exercise_id="chin_tucks") is not None


def test_every_rule_message_is_actionable(catalog):
    for definition in catalog.all():
        for rule in definition.rules:
            assert rule.deviation_message.strip(), f"{definition.key}/{rule.rule_id}"
            assert rule.correction_message.strip(), f"{definition.key}/{rule.rule_id}"


def test_every_exercise_declares_safety_notes(catalog):
    for definition in catalog.all():
        assert definition.safety.stop_conditions, definition.key
        assert definition.safety.precautions, definition.key
