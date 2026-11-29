import pytest
from fastapi.testclient import TestClient

from tutor.languages import LanguageProfile, LevelSystem, get_language
from tutor.main import create_app
from tutor.routers.languages import get_language_registry

# A made-up language and level system, so no real one is named in tests (root CLAUDE.md rule 7).
SCALE = LevelSystem(name="TestScale", levels=("L1", "L2", "L3"))
EXAMPLISH = LanguageProfile(
    code="xx", name="Examplish", native_name="Exemplar", level_system=SCALE, levels=("L1", "L3")
)


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_health(client: TestClient) -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


@pytest.fixture
def fake_registry_client() -> TestClient:
    """A client whose app offers only the made-up EXAMPLISH, through the registry dependency."""
    app = create_app()
    app.dependency_overrides[get_language_registry] = lambda: {"xx": EXAMPLISH}
    return TestClient(app)


def test_languages_lists_each_level_with_its_system_rank(
    fake_registry_client: TestClient,
) -> None:
    response = fake_registry_client.get("/languages")
    assert response.status_code == 200
    assert response.json() == [
        {
            "code": "xx",
            "name": "Examplish",
            "native_name": "Exemplar",
            "level_system": "TestScale",
            "levels": [{"code": "L1", "rank": 1}, {"code": "L3", "rank": 3}],
        }
    ]


def test_unknown_language_raises() -> None:
    with pytest.raises(ValueError, match="Unsupported language"):
        get_language("xx")


def test_profile_rejects_levels_outside_its_system() -> None:
    # A made-up language with a non-CEFR scale, so no real language is hard-coded here.
    scale = LevelSystem(name="TestScale", levels=("L1", "L2", "L3"))
    LanguageProfile(code="xx", name="Test", native_name="Test", level_system=scale, levels=("L1",))
    with pytest.raises(ValueError, match="not part of TestScale"):
        LanguageProfile(
            code="xx", name="Test", native_name="Test", level_system=scale, levels=("A1",)
        )
