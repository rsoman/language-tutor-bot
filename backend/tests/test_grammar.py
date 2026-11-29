"""Spec 006: the grammar topics API contract (answers 501 until the hand-written logic exists).

These tests run against the made-up registry in conftest.py, so no real language is named
(root CLAUDE.md rule 7).
"""

from fastapi.testclient import TestClient

# Not in the made-up registry, and not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"


def test_topics_are_not_implemented_yet(fake_registry_client: TestClient) -> None:
    response = fake_registry_client.get("/grammar/topics", params={"language": "xx", "level": "L1"})
    assert response.status_code == 501
    assert response.json()["detail"] == "Grammar topics are not written yet"


def test_topics_reject_unsupported_language(fake_registry_client: TestClient) -> None:
    params = {"language": UNSUPPORTED_LANGUAGE, "level": "L1"}
    response = fake_registry_client.get("/grammar/topics", params=params)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "language"]


def test_topics_reject_level_the_language_does_not_offer(
    fake_registry_client: TestClient,
) -> None:
    # L2 is part of the level system, but this language offers only L1 and L3.
    response = fake_registry_client.get("/grammar/topics", params={"language": "xx", "level": "L2"})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "level"]


def test_topics_reject_language_and_level_over_16_characters(
    fake_registry_client: TestClient,
) -> None:
    params = {"language": "x" * 17, "level": "L" * 17}
    response = fake_registry_client.get("/grammar/topics", params=params)
    assert response.status_code == 422
    locations = [error["loc"] for error in response.json()["detail"]]
    assert ["query", "language"] in locations
    assert ["query", "level"] in locations


def test_openapi_lists_grammar_topic_out(fake_registry_client: TestClient) -> None:
    schemas = fake_registry_client.get("/openapi.json").json()["components"]["schemas"]
    topic = schemas["GrammarTopicOut"]
    expected = {"id", "title", "example", "times_learned", "best_score", "passed"}
    assert expected <= set(topic["properties"])
    # best_score is nullable: anyOf [ScoreOut, null]
    kinds = [option.get("type") for option in topic["properties"]["best_score"]["anyOf"]]
    assert "null" in kinds
