"""Spec 005: the scenarios API contract (answers 501 until the hand-written logic exists).

These tests run against the made-up registry in conftest.py, so no real language is named
(root CLAUDE.md rule 7).
"""

from fastapi.testclient import TestClient

# Not in the made-up registry, and not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"


def test_scenarios_are_not_implemented_yet(fake_registry_client: TestClient) -> None:
    resp = fake_registry_client.get("/scenarios", params={"language": "xx", "level": "L1"})
    assert resp.status_code == 501
    assert resp.json()["detail"] == "Scenarios are not written yet"


def test_scenarios_reject_unsupported_language(fake_registry_client: TestClient) -> None:
    params = {"language": UNSUPPORTED_LANGUAGE, "level": "L1"}
    resp = fake_registry_client.get("/scenarios", params=params)
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["query", "language"]


def test_scenarios_reject_level_the_language_does_not_offer(
    fake_registry_client: TestClient,
) -> None:
    # L2 is part of the level system, but this language offers only L1 and L3.
    resp = fake_registry_client.get("/scenarios", params={"language": "xx", "level": "L2"})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["query", "level"]


def test_conversation_accepts_a_scenario_id(fake_registry_client: TestClient) -> None:
    body = {"language": "xx", "level": "L1", "scenario_id": "s-1"}
    resp = fake_registry_client.post("/conversations", json=body)
    assert resp.status_code == 501
    schemas = fake_registry_client.get("/openapi.json").json()["components"]["schemas"]
    assert "scenario_id" in schemas["ConversationIn"]["properties"]


def test_openapi_lists_scenario_out(fake_registry_client: TestClient) -> None:
    schemas = fake_registry_client.get("/openapi.json").json()["components"]["schemas"]
    assert "ScenarioOut" in schemas
    expected = {"id", "title", "native_title", "topics", "level", "recommended", "done"}
    assert expected <= set(schemas["ScenarioOut"]["properties"])
