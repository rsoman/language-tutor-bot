"""Shared test fixtures: a made-up language, so tests name no real one (root CLAUDE.md rule 7)."""

import pytest
from fastapi.testclient import TestClient

from tutor.languages import LanguageProfile, LevelSystem, get_language_registry
from tutor.main import create_app

SCALE = LevelSystem(name="TestScale", levels=("L1", "L2", "L3"))
# Offers L1 and L3 only, so L2 is a level of the system that this language does not have.
EXAMPLISH = LanguageProfile(
    code="xx", name="Examplish", native_name="Exemplar", level_system=SCALE, levels=("L1", "L3")
)


@pytest.fixture
def fake_registry_client() -> TestClient:
    """A client whose app offers only the made-up EXAMPLISH, through the registry dependency."""
    app = create_app()
    app.dependency_overrides[get_language_registry] = lambda: {"xx": EXAMPLISH}
    return TestClient(app)
