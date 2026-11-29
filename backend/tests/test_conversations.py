"""Spec 003: the conversation API contract.

The endpoints validate their input and answer 501 until the hand-written conversation
logic exists. These tests pin the contract the frontend is generated from. They run against
the made-up registry in conftest.py, so no real language is named (root CLAUDE.md rule 7).
"""

from fastapi.testclient import TestClient

# Conversation ids are UUIDs (spec 003).
CONVERSATION_ID = "3f2a9c1e-5b7d-4e8a-9c21-7d4e5f6a8b90"
TURNS_URL = f"/conversations/{CONVERSATION_ID}/turns"

# Not in the made-up registry, and not a real language code (ISO 639 reserves qaa-qtz).
UNSUPPORTED_LANGUAGE = "qzz"


def test_start_conversation_is_not_implemented_yet(fake_registry_client: TestClient) -> None:
    resp = fake_registry_client.post("/conversations", json={"language": "xx", "level": "L1"})
    assert resp.status_code == 501
    assert resp.json()["detail"] == "Conversation logic is not written yet"


def test_start_conversation_accepts_any_level_the_language_offers(
    fake_registry_client: TestClient,
) -> None:
    resp = fake_registry_client.post("/conversations", json={"language": "xx", "level": "L3"})
    assert resp.status_code == 501


def test_start_conversation_rejects_unsupported_language(fake_registry_client: TestClient) -> None:
    body = {"language": UNSUPPORTED_LANGUAGE, "level": "L1"}
    resp = fake_registry_client.post("/conversations", json=body)
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["body", "language"]


def test_start_conversation_rejects_level_the_language_does_not_offer(
    fake_registry_client: TestClient,
) -> None:
    # L2 is part of the level system, but this language offers only L1 and L3.
    resp = fake_registry_client.post("/conversations", json={"language": "xx", "level": "L2"})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["loc"] == ["body", "level"]


def test_turn_rejects_empty_message(fake_registry_client: TestClient) -> None:
    resp = fake_registry_client.post(TURNS_URL, json={"message": ""})
    assert resp.status_code == 422


def test_turn_rejects_message_over_500_characters(fake_registry_client: TestClient) -> None:
    resp = fake_registry_client.post(TURNS_URL, json={"message": "a" * 501})
    assert resp.status_code == 422


def test_turn_is_not_implemented_yet(fake_registry_client: TestClient) -> None:
    resp = fake_registry_client.post(TURNS_URL, json={"message": "hello"})
    assert resp.status_code == 501


def test_openapi_lists_the_request_models(fake_registry_client: TestClient) -> None:
    # The response models are the tutor's LLM output, written by the owner (spec 003).
    schemas = fake_registry_client.get("/openapi.json").json()["components"]["schemas"]
    assert {"ConversationIn", "TurnIn"} <= set(schemas)


def test_turn_rejects_message_of_only_spaces(fake_registry_client: TestClient) -> None:
    resp = fake_registry_client.post(TURNS_URL, json={"message": "     "})
    assert resp.status_code == 422


def test_turn_strips_surrounding_spaces_before_the_length_check(
    fake_registry_client: TestClient,
) -> None:
    body = {"message": "  " + "a" * 500 + "  "}
    resp = fake_registry_client.post(TURNS_URL, json=body)
    assert resp.status_code == 501


def test_start_conversation_rejects_language_over_16_characters(
    fake_registry_client: TestClient,
) -> None:
    resp = fake_registry_client.post("/conversations", json={"language": "x" * 17, "level": "L1"})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "string_too_long"


def test_start_conversation_rejects_level_over_16_characters(
    fake_registry_client: TestClient,
) -> None:
    resp = fake_registry_client.post("/conversations", json={"language": "xx", "level": "L" * 17})
    assert resp.status_code == 422
    assert resp.json()["detail"][0]["type"] == "string_too_long"


def test_turn_rejects_conversation_id_that_is_not_a_uuid(fake_registry_client: TestClient) -> None:
    resp = fake_registry_client.post("/conversations/c-1/turns", json={"message": "hello"})
    assert resp.status_code == 422
