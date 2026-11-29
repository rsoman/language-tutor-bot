"""Spec 004: the word lookup API contract (answers 501 until the hand-written lookup exists).

These tests run against the made-up registry in conftest.py, so no real language is named
(root CLAUDE.md rule 7).
"""

from fastapi.testclient import TestClient

# Not in the made-up registry, and not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"


def lookup(client: TestClient, language: str, level: str, query: str) -> int:
    params = {"language": language, "level": level, "query": query}
    return client.get("/words/lookup", params=params).status_code


def test_lookup_is_not_implemented_yet(fake_registry_client: TestClient) -> None:
    params = {"language": "xx", "level": "L1", "query": "word"}
    resp = fake_registry_client.get("/words/lookup", params=params)
    assert resp.status_code == 501
    assert resp.json()["detail"] == "Word lookup is not written yet"


def test_lookup_rejects_unsupported_language(fake_registry_client: TestClient) -> None:
    params = {"language": UNSUPPORTED_LANGUAGE, "level": "L1", "query": "word"}
    resp = fake_registry_client.get("/words/lookup", params=params)
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["query", "language"]


def test_lookup_rejects_level_the_language_does_not_offer(
    fake_registry_client: TestClient,
) -> None:
    # L2 is part of the level system, but this language offers only L1 and L3.
    params = {"language": "xx", "level": "L2", "query": "word"}
    resp = fake_registry_client.get("/words/lookup", params=params)
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["query", "level"]


def test_lookup_rejects_empty_query(fake_registry_client: TestClient) -> None:
    assert lookup(fake_registry_client, "xx", "L1", "") == 422


def test_lookup_rejects_query_over_60_characters(fake_registry_client: TestClient) -> None:
    assert lookup(fake_registry_client, "xx", "L1", "a" * 61) == 422


def test_openapi_lists_the_lookup_parameters(fake_registry_client: TestClient) -> None:
    # The response model is the owner's to write (spec 004); the request side is ours.
    operation = fake_registry_client.get("/openapi.json").json()["paths"]["/words/lookup"]["get"]
    names = {parameter["name"] for parameter in operation["parameters"]}
    assert names == {"language", "level", "query"}


def test_openapi_limits_language_and_level_to_16_characters(
    fake_registry_client: TestClient,
) -> None:
    # security.md: every user-supplied field has a length limit (the same as spec 003).
    operation = fake_registry_client.get("/openapi.json").json()["paths"]["/words/lookup"]["get"]
    limits = {
        parameter["name"]: parameter["schema"].get("maxLength")
        for parameter in operation["parameters"]
    }
    assert limits == {"language": 16, "level": 16, "query": 60}
